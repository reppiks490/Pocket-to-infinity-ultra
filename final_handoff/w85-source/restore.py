#!/usr/bin/env python3
"""Verify local Pocket release parts and optionally restore to a NEW directory.

No downloads, package entrypoints, startup files or activation steps. Provide
a trusted SHA256SUMS or pin its digest separately. See reports/RESTORE-SAFETY.md.
"""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import select
import sqlite3
import stat
import subprocess
import sys
import tarfile
import tempfile
from contextlib import closing, contextmanager

CHUNK = 1 << 20
DECODER_IDLE_SECONDS = 60.0
DIGEST = re.compile(r"[0-9a-fA-F]{64}")
ASSET = re.compile(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,230}")
PYTHON = r"python(?:3(?:\.\d{1,2})?)?"


class Refusal(ValueError):
    """Only authors of these messages can include values in error reports."""


def require(ok, message):
    if not ok:
        raise Refusal(message)


def regular(path):
    """Never follow a final symlink or block opening a substituted pipe."""
    require(stat.S_ISREG(path.lstat().st_mode), "expected a regular input file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        require(stat.S_ISREG(os.fstat(fd).st_mode), "input file changed")
        return os.fdopen(fd, "rb")
    except BaseException:
        try:os.close(fd)
        except OSError:pass
        raise


def physical_sum_line(raw):
    # Interpret only LF, optionally preceded by one CR; never rstrip an
    # arbitrary suffix of filename characters or split on alternate separators.
    if raw.endswith(b"\n"):
        raw=raw[:-1]
        if raw.endswith(b"\r"):raw=raw[:-1]
    require(b"\r" not in raw and b"\n" not in raw,"invalid physical checksum line")
    return raw.decode("utf-8")


def sums_line(line):
    # GNU SHA256SUMS uses one separator space and one explicit mode
    # character (space/text or */binary). Never greedily consume leading
    # filename spaces or a literal asterisk in text-mode names.
    match = re.fullmatch(r"([a-fA-F0-9]{64}) [ *](.+)", line)
    require(match, "invalid SHA256SUMS line")
    return match[2], match[1].lower()


def manifest(directory, name, pin):
    require(ASSET.fullmatch(name), "use a manifest filename inside --parts-dir")
    # The digest must identify the same ordinary manifest descriptor and
    # pathname throughout its read; substitution is not a clean receipt.
    def identity(info):
        return info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns
    path=directory/name
    with regular(path) as f:
        before=identity(os.fstat(f.fileno()))
        data = f.read(CHUNK + 1)
        require(identity(os.fstat(f.fileno()))==before,"release manifest changed during read")
    try:
        require(identity(path.lstat())==before,"release manifest changed after read")
    except OSError:
        raise Refusal("release manifest changed after read") from None
    require(len(data) <= CHUNK, "oversized release manifest")
    digest = hashlib.sha256(data).hexdigest()
    if pin is not None:
        require(DIGEST.fullmatch(pin) and pin.lower() == digest, "manifest SHA-256 mismatch")
    entries = {}
    parts=data.split(b"\n")
    for index,part in enumerate(parts):
        line=physical_sum_line(part+(b"\n" if index<len(parts)-1 else b""))
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        asset, checksum = sums_line(line)
        require(ASSET.fullmatch(asset) and asset != name, "invalid release asset name")
        require(asset not in entries, f"duplicate manifest entry {asset}")
        entries[asset] = checksum
    whole = [n for n in entries if n.endswith((".tar.zst", ".tar.gz"))]
    require(len(whole) == 1, "expected exactly one whole .tar.zst or .tar.gz checksum")
    filename = whole[0]
    expected = entries.pop(filename)
    require(0 < len(entries) <= 1000, "expected 1 to 1000 archive parts")
    # Numeric ordering also supports unpadded names. Never join unrelated stems.
    parts = {}
    prefixes = set()
    for asset, checksum in entries.items():
        match = re.fullmatch(r"((?:.+\.)?part[._-]?)([0-9]{1,9}|[a-z]{2,4})", asset)
        require(match, f"unexpected part name {asset}")
        prefix = match[1]
        require(re.fullmatch(r"part[._-]?", prefix) or
                re.fullmatch(re.escape(filename) + r"\.part[._-]?", prefix),
                "named part prefix does not match whole archive")
        suffix = match[2]
        if suffix.isdigit():
            prefixes.add((match[1], 0))
            i = int(suffix)
        else:
            prefixes.add((match[1], len(suffix)))
            i = 0
            for char in suffix:
                i = 26 * i + ord(char) - ord("a")
        require(i not in parts, f"duplicate part number {i}")
        parts[i] = (asset, checksum)
    require(len(prefixes) == 1, "mixed part prefixes")
    start = min(parts)
    require(start == 0 or (start == 1 and next(iter(prefixes))[1] == 0), "first part must be numbered 0 or 1")
    for i in range(start, max(parts) + 1):
        require(i in parts, f"missing part number {i}")
    return digest, filename, expected, [parts[i] for i in sorted(parts)]


def verify(directory, pieces, expected, output, max_archive_bytes=128 << 30):
    """Hash exactly the bytes later decoded, in a private anonymous file."""
    total = hashlib.sha256()
    size = 0
    observations=[]
    def identity(st):return (st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_ctime_ns)
    def rebind(path,expected):
        try:actual=identity(path.lstat())
        except OSError:raise Refusal("part path observation unavailable") from None
        require(actual==expected,"part path changed")
    for name, checksum in pieces:
        part = hashlib.sha256()
        try:
            path=directory/name
            with regular(path) as source:
                before=identity(os.fstat(source.fileno()))
                rebind(path,before)
                while chunk := source.read(CHUNK):
                    part.update(chunk)
                    total.update(chunk)
                    size += len(chunk)
                    require(size <= max_archive_bytes, "compressed archive byte budget exceeded")
                    if output is not None:
                        require(output.write(chunk)==len(chunk), "short archive spool write")
                require(identity(os.fstat(source.fileno()))==before,"part descriptor changed")
                rebind(path,before)
                observations.append((path,before))
        except FileNotFoundError:
            raise Refusal(f"missing part {name}") from None
        except Refusal as exc:
            raise Refusal(f"{exc}: {name}") from None
        except ValueError:
            raise Refusal(f"not a regular part {name}") from None
        require(part.hexdigest() == checksum, f"hash mismatch part {name}")
    for path,before in observations:rebind(path,before)
    require(size and total.hexdigest() == expected, "whole-archive hash mismatch")
    return size


def verify_spool(archive, expected, size):
    """Point-in-time digest of the anonymous descriptor before decoding.

    Costs one additional bounded sequential read; not continuous integrity
    during decoding or a claim about an external archive's custody.
    """
    def identity(info):return (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns)
    archive.flush()
    before=os.fstat(archive.fileno())
    require(stat.S_ISREG(before.st_mode) and before.st_size==size,"archive spool size mismatch")
    archive.seek(0);remaining=size;digest=hashlib.sha256()
    while block:=archive.read(min(CHUNK,remaining+1)):
        remaining-=len(block);require(remaining>=0,"archive spool grew during readback");digest.update(block)
    require(remaining==0 and identity(os.fstat(archive.fileno()))==identity(before),"archive spool changed during readback")
    require(digest.hexdigest()==expected,"archive spool digest mismatch")
    archive.seek(0)


class DecoderPipe:
    """Bound each no-progress read from the decoder; never read unbounded."""
    def __init__(self, raw):
        self.fd=raw.fileno()
        self.poller=select.poll()
        self.poller.register(self.fd,select.POLLIN|select.POLLHUP|select.POLLERR)

    def read(self, size):
        require(type(size) is int and 0 <= size <= 16*CHUNK,"invalid decoder read size")
        if size==0:return b""
        events=self.poller.poll(max(1,int(DECODER_IDLE_SECONDS*1000)))
        require(events,"decoder idle read deadline exceeded")
        return os.read(self.fd,size)


@contextmanager
def decoded(archive, filename):
    """No shell, no inherited archive options, no decoder running after a refusal."""
    command = (["/usr/bin/zstd", "-dqc", "-M128MB"] if filename.endswith(".zst")
               else ["/usr/bin/gzip", "-dc"])
    archive.seek(0)
    with subprocess.Popen(command, stdin=archive, stdout=subprocess.PIPE,
                          stderr=subprocess.DEVNULL, cwd="/",
                          env={"PATH": "/usr/bin:/bin", "LANG": "C"}) as process:
        try:
            yield DecoderPipe(process.stdout)
            try:
                status=process.wait(timeout=DECODER_IDLE_SECONDS)
            except subprocess.TimeoutExpired:
                raise Refusal("decoder exit deadline exceeded") from None
            require(status == 0, "decompression failed")
        finally:
            if process.poll() is None:
                process.kill()


class StrictMember(tarfile.TarInfo):
    """tarfile normally tolerates some corrupt headers after the first one."""
    @classmethod
    def fromtarfile(cls, archive):
        try:
            return super().fromtarfile(archive)
        except tarfile.EOFHeaderError:
            raise
        except tarfile.HeaderError:
            raise Refusal("invalid or missing tar header") from None

    def _proc_member(self, archive):
        # Cap extension reads *before* tarfile allocates PAX or GNU long names.
        if self.type in (tarfile.XHDTYPE, tarfile.GNUTYPE_LONGNAME,
                         tarfile.GNUTYPE_LONGLINK, tarfile.SOLARIS_XHDTYPE):
            level = getattr(archive, "_extensions", 0)
            require(level < 4 and 0 <= self.size <= 65536, "oversized tar metadata")
            archive._extensions = level + 1
            try:
                return super()._proc_member(archive)
            finally:
                archive._extensions = level
        require(self.type in (tarfile.REGTYPE, tarfile.AREGTYPE, tarfile.DIRTYPE,
                              tarfile.SYMTYPE, tarfile.LNKTYPE), "unsupported tar member")
        require(self.size >= 0, "negative member size")
        return super()._proc_member(archive)

    def _proc_gnusparse_10(self, *args):
        raise Refusal("sparse storage unsupported")


def relative(name):
    path = PurePosixPath(name)
    require(0 < len(name) <= 4096 and "\\" not in name and "\0" not in name
            and not path.is_absolute() and ".." not in path.parts
            and len(path.parts) <= 128, "unsafe member path")
    return path


def check_symlink(path, target):
    require(0 < len(target) <= 4096 and "\\" not in target and "\0" not in target,
            "invalid link target")
    dest = PurePosixPath(target)
    if dest.is_absolute():
        # Permit only the standard interpreter link inside an activated venv.
        require(re.fullmatch(rf"activated/[^/]+/venv/bin/{PYTHON}", str(path))
                and re.fullmatch(rf"/usr/(?:local/)?bin/{PYTHON}", target),
                "external link target")
        return
    # Dot-dot is allowed only at the front. A later dot-dot could traverse
    # a directory link and escape despite a superficially safe lexical path.
    depth = len(path.parent.parts)
    for component in dest.parts:
        if component != "..":
            depth = -1
        else:
            require(depth > 0, "unsafe relative symlink")
            depth -= 1


def unpack(stream, root, links, max_bytes, max_members, link_receipts=None, file_receipts=None, tree_receipts=None):
    count = size = link_count = symlink_readbacks = hardlink_readbacks = regular_count = 0
    # One explicit member per normalized archive path. An implicit parent
    # created during unpack is not an explicit member and may appear later.
    # Keep the path ledger off the Python heap, in an auto-deleted SQLite DB.
    with closing(sqlite3.connect("")) as seen, tarfile.open(mode="r|", fileobj=stream, tarinfo=StrictMember) as archive:
        seen.execute("PRAGMA cache_size=-2048")
        seen.execute("CREATE TABLE members(path TEXT PRIMARY KEY, size INTEGER, digest TEXT) WITHOUT ROWID")
        if tree_receipts is not None:
            seen.execute("CREATE TABLE tree_paths(path TEXT PRIMARY KEY, kind TEXT NOT NULL) WITHOUT ROWID")
        while member := archive.next():
            archive.members.clear()  # keep no in-memory directory of the body
            count += 1
            require(count <= max_members, "too many members")
            path = relative(member.name)
            try:
                seen.execute("INSERT INTO members(path) VALUES (?)",(str(path),))
            except sqlite3.IntegrityError:
                raise Refusal("duplicate explicit archive member path") from None
            require(member.sparse is None and 0 <= member.size <= max_bytes - size,
                    "invalid size, sparse member or storage limit exceeded")
            require(member.isfile() or member.size == 0, "unexpected member payload")
            if tree_receipts is not None:
                kind=("directory" if member.isdir() else "symlink" if member.issym() else "regular")
                for parent in path.parents:
                    if parent.parts:
                        seen.execute("INSERT OR IGNORE INTO tree_paths VALUES (?,'directory')",(str(parent),))
                if path.parts:
                    seen.execute("INSERT OR IGNORE INTO tree_paths VALUES (?,?)",(str(path),kind))
                    require(seen.execute("SELECT kind FROM tree_paths WHERE path=?",(str(path),)).fetchone()==(kind,),"archive tree kind conflict")
            dest = root / path
            dest.parent.mkdir(mode=0o700, exist_ok=True, parents=True)
            if member.isdir():
                dest.mkdir(mode=0o700, exist_ok=True)
            elif member.issym():
                check_symlink(path, member.linkname)
                # Store on disk. Never traverse archive symlinks while writing.
                links.write(json.dumps([str(path), member.linkname]) + "\n")
                link_count += 1
            elif member.islnk():
                target = root / relative(member.linkname)
                require(target.is_file(), "hard link requires earlier regular member")
                os.link(target, dest, follow_symlinks=False)
                source_info, linked_info = target.lstat(), dest.lstat()
                require(stat.S_ISREG(source_info.st_mode) and stat.S_ISREG(linked_info.st_mode)
                        and (source_info.st_dev, source_info.st_ino) == (linked_info.st_dev, linked_info.st_ino),
                        "hardlink readback mismatch")
                # Bind the earlier regular archive payload digest, including
                # chains of prior hardlinks, not just pathname/inode metadata.
                original=seen.execute("SELECT size,digest FROM members WHERE path=?",
                                      (str(relative(member.linkname)),)).fetchone()
                require(original is not None and original[0]==source_info.st_size
                        and original[1] is not None,"hardlink source lacks original payload receipt")
                seen.execute("UPDATE members SET size=?,digest=? WHERE path=?",(*original,str(path)))
                if link_receipts is not None:
                    link_receipts.write(json.dumps(["hardlink",str(path),str(relative(member.linkname)),
                                      source_info.st_dev,source_info.st_ino,*original])+"\n")
                hardlink_readbacks += 1
                link_count += 1
            elif member.isfile():
                size += member.size
                measured=hashlib.sha256()
                with archive.extractfile(member) as data, dest.open("xb") as out:
                    while block := data.read(CHUNK):
                        require(out.write(block)==len(block),"short regular member write");measured.update(block)
                    require(out.tell() == member.size, "truncated member")
                dest.chmod(0o700 if member.mode & 0o111 else 0o600)
                payload_digest=measured.hexdigest();regular_count+=1
                seen.execute("UPDATE members SET size=?,digest=? WHERE path=?",
                             (member.size,payload_digest,str(path)))
                if file_receipts is not None:
                    st=dest.lstat();require(stat.S_ISREG(st.st_mode) and st.st_size==member.size,"regular member identity changed")
                    file_receipts.write(json.dumps([str(path),st.st_dev,st.st_ino,stat.S_IMODE(st.st_mode),member.size,payload_digest])+"\n")
            else:
                raise Refusal("unsupported member")
        # One zero header was consumed by next(). Require the second and drain
        # any padding, ensuring the decoder checks its checksum and terminates.
        require(count and archive.fileobj.read(512) == bytes(512), "missing tar footer")
        padding = 0
        while chunk := archive.fileobj.read(CHUNK):
            padding += len(chunk)
            require(padding <= 16 * CHUNK and not chunk.strip(b"\0"), "invalid tar padding")
        require(padding % 512 == 0, "partial tar block")
        tree_count=0
        if tree_receipts is not None:
            for name,kind in seen.execute("SELECT path,kind FROM tree_paths ORDER BY path"):
                tree_count+=1
                require(tree_count<=max_members*128,"archive tree path budget exceeded")
                directory_identity=None
                if kind=="directory":
                    st=(root/relative(name)).lstat()
                    require(stat.S_ISDIR(st.st_mode),"archive tree directory changed")
                    directory_identity=[st.st_dev,st.st_ino,stat.S_IMODE(st.st_mode)]
                tree_receipts.write(json.dumps([name,kind,directory_identity])+"\n")
    links.seek(0)
    for row in links:
        name, target = json.loads(row)
        dest = root / name
        # Parents were created as directories before installing any links.
        # An existing file or directory cannot be replaced by symlink_to.
        dest.symlink_to(target)
        require(dest.is_symlink() and os.readlink(dest) == target, "symlink readback mismatch")
        if link_receipts is not None:link_receipts.write(json.dumps(["symlink",name,target])+"\n")
        symlink_readbacks += 1
    require(symlink_readbacks + hardlink_readbacks == link_count, "link readback coverage mismatch")
    result={"members": count, "unique_explicit_member_paths": count, "file_bytes": size, "regular_payloads":regular_count, "links": link_count,
            "symlink_readbacks": symlink_readbacks, "hardlink_readbacks": hardlink_readbacks}
    if tree_receipts is not None:result["archive_tree_path_count"]=tree_count
    return result


def stage_observation(st):
    return (st.st_dev,st.st_ino,st.st_size,stat.S_IMODE(st.st_mode),st.st_mtime_ns,st.st_ctime_ns)


def verify_archive_tree(root,ledger,expected,observations=None,expected_observations=None):
    """Exact archive-defined path/type closure, including implicit directories.

    Disk-backed expected membership and depth-first bounded traversal. Existing
    file/link receipts bind contents; directory identity is a separate check.
    This is an observation of the private stage, not continuous atomic proof.
    """
    ledger.seek(0);count=observed=0
    try:
        with closing(sqlite3.connect("")) as remaining:
            remaining.execute("PRAGMA cache_size=-2048")
            remaining.execute("CREATE TABLE paths(path TEXT PRIMARY KEY,kind TEXT,dir_identity TEXT) WITHOUT ROWID")
            for line in ledger:
                count+=1;require(count<=expected,"archive tree receipt count mismatch")
                name,kind,ident=json.loads(line);rel=relative(name)
                require(rel.parts and kind in ("directory","regular","symlink"),"invalid archive tree receipt")
                try:remaining.execute("INSERT INTO paths VALUES (?,?,?)",(str(rel),kind,json.dumps(ident)))
                except sqlite3.IntegrityError:raise Refusal("duplicate archive tree receipt") from None
            require(count==expected,"archive tree receipt count mismatch")
            if observations is not None:
                require(type(expected_observations) is int and 0<=expected_observations<=expected,"archive tree observation count invalid")
                remaining.execute("CREATE TABLE observations(path TEXT PRIMARY KEY,identity TEXT NOT NULL) WITHOUT ROWID")
                observations.seek(0);n=0
                for line in observations:
                    n+=1;require(n<=expected_observations,"archive tree observation count mismatch")
                    member,identity=json.loads(line);path=relative(member)
                    require(path.parts,"archive tree observation path invalid")
                    try:remaining.execute("INSERT INTO observations VALUES (?,?)",(str(path),json.dumps(identity)))
                    except sqlite3.IntegrityError:raise Refusal("duplicate archive tree observation") from None
                require(n==expected_observations,"archive tree observation count mismatch")
            # Retain full traversal observations until ALL sibling walks
            # finish. An earlier subtree can change while scanning a later
            # sibling without modifying the root or later directory.
            remaining.execute("CREATE TABLE final_seen(path TEXT PRIMARY KEY,kind TEXT NOT NULL,identity TEXT NOT NULL) WITHOUT ROWID")
            def remember(path,kind,info):
                remaining.execute("INSERT INTO final_seen VALUES (?,?,?)",
                                  (str(path.relative_to(root)),kind,json.dumps(info)))
            def visit(path,depth,expected_state=None):
                nonlocal observed
                require(depth<=128 and path.resolve(strict=True)==path,"archive tree directory changed")
                before=stage_observation(path.lstat())
                require(expected_state is None or before==expected_state,"archive tree directory changed before traversal")
                with os.scandir(path) as entries:
                    for entry in entries:
                        observed+=1;require(observed<=expected,"archive tree contains additional paths")
                        item=Path(entry.path);rel=str(item.relative_to(root));st=entry.stat(follow_symlinks=False)
                        kind=("directory" if stat.S_ISDIR(st.st_mode) else "regular" if stat.S_ISREG(st.st_mode) else "symlink" if stat.S_ISLNK(st.st_mode) else "unsupported")
                        row=remaining.execute("SELECT kind,dir_identity FROM paths WHERE path=?",(rel,)).fetchone()
                        require(row is not None and row[0]==kind,"archive tree path or type changed")
                        if kind=="directory":
                            require(json.loads(row[1])==[st.st_dev,st.st_ino,stat.S_IMODE(st.st_mode)],"archive tree directory identity changed")
                        elif observations is not None:
                            observed_identity=remaining.execute("SELECT identity FROM observations WHERE path=?",(rel,)).fetchone()
                            require(observed_identity is not None and json.loads(observed_identity[0])==list(stage_observation(st)),"archive tree payload or link observation changed")
                            remaining.execute("DELETE FROM observations WHERE path=?",(rel,))
                        remaining.execute("DELETE FROM paths WHERE path=?",(rel,))
                        if kind=="directory":visit(item,depth+1,stage_observation(st))
                        else:remember(item,kind,stage_observation(st))
                require(stage_observation(path.lstat())==before,"archive tree directory changed during traversal")
                remember(path,"directory",before)
            visit(root,0)
            if observations is not None:
                require(remaining.execute("SELECT 1 FROM observations LIMIT 1").fetchone() is None,"archive tree observation coverage mismatch")
            require(observed==expected and remaining.execute("SELECT 1 FROM paths LIMIT 1").fetchone() is None,"archive tree missing paths")
            final_count=0
            for name,kind,identity in remaining.execute("SELECT path,kind,identity FROM final_seen"):
                path=root/relative(name)
                require(path.parent.resolve(strict=True)==path.parent,"archive tree parent changed after traversal")
                st=path.lstat()
                matches_type=(stat.S_ISDIR(st.st_mode) if kind=="directory" else stat.S_ISREG(st.st_mode) if kind=="regular" else stat.S_ISLNK(st.st_mode))
                require(matches_type and list(stage_observation(st))==json.loads(identity),
                        "archive tree observation changed after sibling traversal")
                final_count+=1
            require(final_count==expected+1,"archive tree final observation coverage mismatch")
    except OSError:raise Refusal("archive tree readback failed") from None
    return observed


def verify_regular_receipts(root,ledger,expected_count,expected_bytes,observations=None):
    """Read every original regular archive payload once before publication.

    No full directory-tree or continuous/atomic claim; additional unmanifested
    paths require a complete external file manifest. Bounded by extraction size.
    """
    ledger.seek(0);count=size=0
    identity=stage_observation
    try:
        with closing(sqlite3.connect(""))as seen:
            seen.execute("CREATE TABLE paths(path TEXT PRIMARY KEY) WITHOUT ROWID")
            for line in ledger:
                count+=1;require(count<=expected_count,"regular payload count mismatch")
                name,dev,ino,mode,length,pin=json.loads(line);rel=relative(name);item=root/rel
                try:seen.execute("INSERT INTO paths VALUES (?)",(str(rel),))
                except sqlite3.IntegrityError:raise Refusal("duplicate regular payload receipt") from None
                require(type(length) is int and 0<=length<=expected_bytes-size and type(pin) is str and DIGEST.fullmatch(pin),"regular payload budget or pin mismatch")
                require(item.resolve(strict=True)==item,"regular payload changed after unpack")
                with regular(item)as source:
                    before=identity(os.fstat(source.fileno()))
                    require(before[:4]==(dev,ino,length,mode),"regular payload changed after unpack")
                    h=hashlib.sha256();remaining=length
                    while block:=source.read(min(CHUNK,remaining+1)):
                        remaining-=len(block);require(remaining>=0,"regular payload changed during readback");h.update(block)
                    require(remaining==0 and h.hexdigest()==pin and identity(os.fstat(source.fileno()))==before and identity(item.lstat())==before,"regular payload changed during readback")
                if observations is not None:observations.write(json.dumps([str(rel),before])+"\n")
                size+=length
        require(count==expected_count and size==expected_bytes,"regular payload receipt coverage mismatch")
    except OSError:raise Refusal("regular payload changed after unpack") from None
    return count,size


def verify_link_receipts(root, ledger, expected, max_bytes=128 << 30, observations=None):
    """Rebind explicit link observations including source payload digests.

    Hash each distinct linked inode once under the original extraction byte
    budget; cache only stable observed identities in a disk-backed ledger.
    This is a point-in-time private staging check, not a full tree certificate.
    """
    ledger.seek(0);count=hashed_bytes=0
    identity=stage_observation
    try:
        with closing(sqlite3.connect("")) as cache:
            cache.execute("CREATE TABLE measured(key TEXT PRIMARY KEY, state TEXT, digest TEXT) WITHOUT ROWID")
            for raw in ledger:
                count+=1;require(count<=expected,"link receipt count mismatch")
                row=json.loads(raw);kind,name,target=row[:3];item=root/relative(name)
                require(item.parent.resolve(strict=True)==item.parent,"link parent changed after unpack")
                if kind=="symlink":
                    st=item.lstat();before=identity(st)
                    require(len(row)==3 and stat.S_ISLNK(st.st_mode) and os.readlink(item)==target and identity(item.lstat())==before,"symlink changed after unpack")
                elif kind=="hardlink":
                    require(len(row)==7,"invalid hardlink receipt");source=root/relative(target)
                    require(item.resolve(strict=True)==item and source.resolve(strict=True)==source,"hardlink path changed after unpack")
                    dev,ino,length,digest=row[3:]
                    require(type(length) is int and length>=0 and type(digest) is str and DIGEST.fullmatch(digest),"invalid hardlink payload pin")
                    for path in (item,source):
                        info=path.lstat()
                        require(stat.S_ISREG(info.st_mode) and (info.st_dev,info.st_ino,info.st_size)==(dev,ino,length),"hardlink changed after unpack")
                    key=json.dumps((dev,ino))
                    with regular(item) as f:
                        before=identity(os.fstat(f.fileno()));state=json.dumps(before)
                        require(before[:3]==(dev,ino,length),"hardlink changed before readback")
                        known=cache.execute("SELECT state,digest FROM measured WHERE key=?",(key,)).fetchone()
                        if known is None:
                            require(length<=max_bytes-hashed_bytes,"hardlink payload readback budget exceeded")
                            h=hashlib.sha256();remaining=length
                            while block:=f.read(min(CHUNK,remaining+1)):
                                remaining-=len(block);require(remaining>=0,"hardlink grew during readback");h.update(block)
                            require(remaining==0,"hardlink shrank during readback")
                            actual=h.hexdigest();hashed_bytes+=length
                            cache.execute("INSERT INTO measured VALUES(?,?,?)",(key,state,actual))
                        else:
                            require(known[0]==state,"hardlink changed between readbacks");actual=known[1]
                        require(actual==digest,"hardlink payload changed after unpack")
                        require(identity(os.fstat(f.fileno()))==before and identity(item.lstat())==before
                                and identity(source.lstat())==before,"hardlink changed during readback")
                else:raise Refusal("unknown link receipt")
                if observations is not None:observations.write(json.dumps([str(relative(name)),before])+"\n")
            require(count==expected,"link receipt count mismatch")
    except OSError:
        raise Refusal("link changed after unpack") from None
    return count


def check_files(directory, name, root, limit, pin=None, require_complete=False, max_bytes=128 << 30):
    """Check a separate, trusted list of individual files relative to the body."""
    require(ASSET.fullmatch(name), "use a file manifest inside --parts-dir")
    require(pin is None or DIGEST.fullmatch(pin), "invalid file manifest SHA-256 pin")
    checks = lines = hashed_inodes = hashed_bytes = 0
    digest = hashlib.sha256()
    # Keep duplicate detection off the Python heap even for large manifests.
    with regular(directory / name) as source, closing(
            sqlite3.connect(root.parent / "checked.sqlite")) as db:
        db.execute("CREATE TABLE seen(path TEXT PRIMARY KEY, identity TEXT) WITHOUT ROWID")
        db.execute("CREATE TABLE measured(identity TEXT PRIMARY KEY, digest TEXT NOT NULL) WITHOUT ROWID")
        def identity(st):
            return json.dumps((st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns))
        manifest_identity = identity(os.fstat(source.fileno()))
        while raw := source.readline(4352):
            lines += 1
            require(lines <= limit + 1024, "file manifest exceeds line budget")
            digest.update(raw)
            require(len(raw) < 4352, "oversized file manifest line")
            line = physical_sum_line(raw)
            if not line.strip() or line.startswith("#"):
                continue
            checks += 1
            require(checks <= limit, "file manifest exceeds member budget")
            member, expected = sums_line(line)
            path = relative(member)
            try:
                db.execute("INSERT INTO seen(path) VALUES (?)", (str(path),))
            except sqlite3.IntegrityError:
                raise Refusal(f"duplicate file check {checks}") from None
            item = root / path
            require(item.resolve(strict=True) == item, f"link in file check {checks}")
            with regular(item) as f:
                info = os.fstat(f.fileno())
                key = identity(info)
                cached = db.execute("SELECT digest FROM measured WHERE identity=?", (key,)).fetchone()
                if cached is None:
                    measured = hashlib.sha256()
                    remaining = info.st_size
                    require(remaining <= max_bytes - hashed_bytes, "file readback byte budget exceeded")
                    while block := f.read(min(CHUNK, remaining + 1)):
                        remaining -= len(block)
                        require(remaining >= 0, "file grew during readback")
                        measured.update(block)
                    require(remaining == 0, "file shrank during readback")
                    actual = measured.hexdigest()
                    db.execute("INSERT INTO measured VALUES (?,?)", (key, actual))
                    hashed_inodes += 1
                    hashed_bytes += info.st_size
                else:
                    actual = cached[0]
                require(identity(os.fstat(f.fileno())) == key and identity(item.lstat()) == key,
                        "file changed during readback")
            require(actual == expected, f"hash mismatch file check {checks}")
            db.execute("UPDATE seen SET identity=? WHERE path=?", (key, str(path)))
        require(identity(os.fstat(source.fileno())) == manifest_identity
                and identity((directory / name).lstat()) == manifest_identity,
                "file manifest changed during readback")
        require(checks, "empty file manifest")
        measured = digest.hexdigest()
        require(pin is None or pin.lower() == measured, "file manifest SHA-256 mismatch")
        result = {"listed_files": checks, "file_manifest_sha256": measured,
                  "file_manifest_pinned": pin is not None, "hashed_regular_inodes": hashed_inodes,
                  "hashed_file_bytes": hashed_bytes, "complete_regular_files": False}
        if require_complete:
            # Count ordinary file paths, including hardlink paths, without
            # following or certifying symlinks or directory metadata.
            def walk_error(error):
                raise error
            # Record each ordinary directory BEFORE its listing (root here,
            # descendants when observed in their parent's listing). A new
            # unlisted member after enumeration changes directory identity.
            # Use the existing disk-backed ledger, not an unbounded heap.
            db.execute("CREATE TABLE dirs(path TEXT PRIMARY KEY, identity TEXT) WITHOUT ROWID")
            def remember_dir(item):
                info=item.lstat()
                require(stat.S_ISDIR(info.st_mode) and item.resolve(strict=True)==item,
                        "ordinary staged directory required")
                db.execute("INSERT INTO dirs VALUES (?,?)", (str(item.relative_to(root)),identity(info)))
            remember_dir(root)
            dir_count=1;visited=0
            total = 0
            for directory_path, dirnames, filenames in os.walk(root, followlinks=False, onerror=walk_error):
                current=Path(directory_path)
                expected=db.execute("SELECT identity FROM dirs WHERE path=?",(str(current.relative_to(root)),)).fetchone()
                require(expected is not None and identity(current.lstat())==expected[0],"staged directory changed during coverage walk")
                children=[]
                for dirname in dirnames:
                    item=current/dirname
                    if stat.S_ISLNK(item.lstat().st_mode):continue
                    dir_count+=1
                    require(dir_count<=1+128*limit,"complete directory check exceeds member depth budget")
                    remember_dir(item);children.append(dirname)
                dirnames[:]=children
                visited+=1
                for filename in filenames:
                    item = Path(directory_path) / filename
                    mode = item.lstat().st_mode
                    if stat.S_ISLNK(mode):
                        continue
                    require(stat.S_ISREG(mode), "unexpected nonregular staged file")
                    total += 1
                    require(total <= limit, "complete file check exceeds member budget")
                    require(db.execute("SELECT 1 FROM seen WHERE path=?",
                                      (str(item.relative_to(root)),)).fetchone() is not None,
                            "unlisted regular file")
            require(total == checks and visited==dir_count, "file manifest coverage mismatch")
            result.update(regular_file_paths=total, complete_regular_files=True)
        # Revalidate each previously measured path after all reads. Hardlink
        # hash caching is safe only while the measured inode identity remains
        # unchanged; this is a point-in-time check in the private staging area.
        for member, key in db.execute("SELECT path,identity FROM seen"):
            item = root / member
            require(item.resolve(strict=True) == item and identity(item.lstat()) == key,
                    "file changed after readback")
        if require_complete:
            for member,key in db.execute("SELECT path,identity FROM dirs"):
                item=root/member
                require(item.resolve(strict=True)==item and identity(item.lstat())==key,
                        "staged directory changed after coverage walk")
    return result


def registry_snapshot_identity(root):
    """Point-in-time identity of a checkpointed regular staged registry."""
    path=root/"index/catalog.sqlite"
    try:
        info=path.lstat()
        require(stat.S_ISREG(info.st_mode) and path.resolve(strict=True)==path,"registry changed during readback")
        require(not any(os.path.lexists(str(path)+suffix) for suffix in ("-wal","-journal","-shm")),"registry must be checkpointed")
        return info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns
    except OSError:
        raise Refusal("registry unavailable during readback") from None


def check_registry(root, expected):
    path=root/"index/catalog.sqlite"
    before=registry_snapshot_identity(root)
    require(before[2] <= 512 * CHUNK, "registry exceeds 512 MiB")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        if hasattr(db, "setlimit"):
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 16 * CHUNK)
        budget = iter(range(1000))
        db.set_progress_handler(lambda: next(budget, None) is None, 100000)
        db.execute("PRAGMA query_only=ON")
        require(db.execute("SELECT type FROM pragma_table_list "
                           "WHERE schema='main' AND name='records'").fetchone() == ("table",),
                "missing records table")
        columns={row[1] for row in db.execute("PRAGMA main.table_xinfo(records)") if row[6]==0}
        require({"idx","kind"}<=columns,"ordinary stored registry count columns required")
        # Count agreement and a valid page layout do not establish index consistency.
        # Use the existing SQL instruction budget for full index verification.
        require(db.execute("PRAGMA integrity_check(1)").fetchall() == [("ok",)],
                "registry integrity check failed")
        require(db.execute("PRAGMA foreign_key_check").fetchone() is None,
                "registry foreign key integrity check failed")
        counts = db.execute("SELECT count(*), count(DISTINCT idx), "
                            "count(*) FILTER(WHERE kind COLLATE BINARY='local'), "
                            "count(*) FILTER(WHERE kind COLLATE BINARY='remote') FROM records").fetchone()
        require(counts[0] == counts[1], "duplicate or missing record IDs")
        db.create_function("valid_kind", 1, lambda v: int(isinstance(v, str) and bool(v.strip())
                           and not any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in v)), deterministic=True)
        require(db.execute("SELECT count(*) FROM records WHERE typeof(idx)!=\'integer\' OR idx<0 "
                           "OR NOT valid_kind(kind)").fetchone()[0] == 0,
                "invalid record ID or kind")
        result = dict(zip(("total", "local", "remote"), (counts[0], counts[2], counts[3])))
        for key, value in expected.items():
            if value is not None:
                require(result[key] == value, f"registry {key} count mismatch")
    require(registry_snapshot_identity(root) == before, "registry changed during readback")
    return result


def stage_identity(root):
    info=root.lstat()
    require(stat.S_ISDIR(info.st_mode),"ordinary restore stage root required")
    return info.st_dev,info.st_ino


def publish(stage, dest):
    # No check-then-replace race, including with an empty destination directory.
    libc = ctypes.CDLL(None, use_errno=True)
    require(sys.platform.startswith("linux") and hasattr(libc, "renameat2"),
            "safe publication requires Linux renameat2")
    if libc.renameat2(-100, os.fsencode(stage), -100, os.fsencode(dest), 1) != 0:
        raise OSError(ctypes.get_errno(), "destination changed or unavailable")


def manifest_path_observation(directory,name):
    require(type(name) is str and ASSET.fullmatch(name),"invalid manifest filename")
    try:st=(directory/name).lstat()
    except OSError:raise Refusal("manifest path observation unavailable") from None
    require(stat.S_ISREG(st.st_mode),"manifest path is not ordinary")
    return (st.st_dev,st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_ctime_ns)


def restore(a):
    require(all(type(n) is int and n > 0 for n in (a.max_archive_bytes,a.max_bytes,a.max_members)),
            "restore budgets must be positive integers")
    require(type(a.verify_only) is bool and (a.dest is None) == a.verify_only
            and type(a.require_complete_files) is bool, "choose exactly one explicit restore mode")
    require(not (a.require_complete_files or a.files_manifest_sha256 is not None) or bool(a.files_sums),
            "file verification options require a file manifest")
    require(not a.verify_only or not a.files_sums, "individual file checks require a restore destination")
    counts = {"total": a.expect_records, "local": a.expect_local, "remote": a.expect_remote}
    require(all(v is None or (type(v) is int and v >= 0) for v in counts.values()),
            "registry expectation must be a nonnegative integer")
    require(not a.verify_only or not any(v is not None for v in counts.values()),
            "registry checks require a restore destination")
    if counts["total"] is not None:
        require(sum(counts[k] or 0 for k in ("local", "remote")) <= counts["total"],
                "registry expectation totals conflict")
    directory = a.parts_dir.resolve(strict=True)
    release_observation=manifest_path_observation(directory,a.sums)
    def rebind_release():
        require(manifest_path_observation(directory,a.sums)==release_observation,"release manifest changed across verification stages")
    digest, name, expected, pieces = manifest(directory, a.sums, a.manifest_sha256)
    rebind_release()
    report = {"manifest_sha256": digest, "manifest_pinned": a.manifest_sha256 is not None,
              "archive_sha256": expected, "parts": len(pieces),
              "activated": False, "executed": False, "archive_spool_readback_verified": False}
    if a.verify_only:
        report["archive_bytes"] = verify(directory, pieces, expected, None, a.max_archive_bytes)
        report["parts_path_observation_verified"]=True
        rebind_release()
        report["manifest_path_observation_verified"]=True
        return {**report, "status": "VERIFIED_DIGESTS"}
    dest = a.dest.absolute()
    require(dest.name not in ("", ".", "..") and not os.path.lexists(dest),
            "destination must be a new path")
    dest = dest.parent.resolve(strict=True) / dest.name
    with tempfile.TemporaryDirectory(prefix=".pocket-stage-", dir=dest.parent) as work, tempfile.TemporaryFile("w+t",dir=work) as link_receipts, tempfile.TemporaryFile("w+t",dir=work) as file_receipts, tempfile.TemporaryFile("w+t",dir=work) as tree_receipts, tempfile.TemporaryFile("w+t",dir=work) as observations:
        root = Path(work) / "body"
        root.mkdir(mode=0o700)
        original_stage=stage_identity(root)
        with tempfile.TemporaryFile(dir=work, buffering=0) as archive:
            report["archive_bytes"] = verify(directory, pieces, expected, archive, a.max_archive_bytes)
            report["parts_path_observation_verified"]=True
            rebind_release()
            verify_spool(archive, expected, report["archive_bytes"])
            report["archive_spool_readback_verified"] = True
            with decoded(archive, name) as stream, tempfile.TemporaryFile("w+t", dir=work) as links:
                report.update(unpack(stream, root, links, a.max_bytes, a.max_members,link_receipts,file_receipts,tree_receipts))
        rebind_release()
        require(stage_identity(root)==original_stage,"restore stage changed after unpack")
        registry_before=None
        report["registry_checks"] = {"integrity_check": "not_verified",
                                     "foreign_key_check": "not_verified",
                                     "check_constraints": "not_verified"}
        if any(v is not None for v in counts.values()):
            registry_before=registry_snapshot_identity(root)
            report["registry"] = check_registry(root, counts)
            # The immutable read-only SQLite integrity check is not a certificate
            # for arbitrary CHECK constraints, and no body code is executed.
            report["registry_checks"].update(integrity_check="ok", foreign_key_check="ok")
        require(stage_identity(root)==original_stage,"restore stage changed before final file readback")
        # File hashes must be verified after registry inspection, not before a
        # later step can change the staged bytes. Rebind registry identity to
        # its earlier count receipt after the final file reads.
        file_observation=None
        if a.files_sums:
            file_observation=manifest_path_observation(directory,a.files_sums)
            report.update(check_files(directory, a.files_sums, root, a.max_members, a.files_manifest_sha256, a.require_complete_files, a.max_bytes))
        if file_observation is not None:
            require(manifest_path_observation(directory,a.files_sums)==file_observation,"file manifest changed across verification stages")
        rebind_release()
        if registry_before is not None:
            require(registry_snapshot_identity(root)==registry_before,"registry changed across verification stages")
        report["registry_file_receipts_stage_rebound"]=registry_before is not None and bool(a.files_sums)
        report["link_stage_readbacks"]=verify_link_receipts(root,link_receipts,report["links"],a.max_bytes,observations=observations)
        report["regular_payload_stage_readbacks"],report["regular_payload_stage_bytes"]=verify_regular_receipts(root,file_receipts,report["regular_payloads"],report["file_bytes"],observations=observations)
        observation_count=report["regular_payloads"]+report["links"]
        report["archive_tree_path_stage_readbacks"]=verify_archive_tree(root,tree_receipts,report["archive_tree_path_count"],observations=observations,expected_observations=observation_count)
        report["archive_tree_non_directory_observations_rebound"]=observation_count
        require(stage_identity(root)==original_stage,"restore stage changed before publication")
        rebind_release()
        if file_observation is not None:
            require(manifest_path_observation(directory,a.files_sums)==file_observation,"file manifest changed before publication")
        report["manifest_path_observation_verified"]=True
        report["file_manifest_path_observation_verified"]=file_observation is not None
        publish(root, dest)
    return {**report, "status": "RESTORED_QUARANTINED"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parts-dir", type=Path, required=True)
    parser.add_argument("--sums", default="SHA256SUMS")
    parser.add_argument("--manifest-sha256", help="out-of-band digest of SHA256SUMS")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dest", type=Path, help="new directory in an existing trusted parent")
    mode.add_argument("--verify-only", action="store_true", help="just verify both checksum levels")
    parser.add_argument("--files-sums", help="optional trusted SHA256SUMS for staged body files")
    parser.add_argument("--files-manifest-sha256", help="out-of-band digest of --files-sums")
    parser.add_argument("--require-complete-files", action="store_true", help="require the file manifest to list every staged regular file path; excludes symlinks and directory metadata")
    parser.add_argument("--max-archive-bytes", type=int, default=128 << 30, help="compressed bytes before staging or digest verification")
    parser.add_argument("--max-bytes", type=int, default=128 << 30)
    parser.add_argument("--max-members", type=int, default=2_000_000)
    parser.add_argument("--expect-records", type=int)
    parser.add_argument("--expect-local", type=int)
    parser.add_argument("--expect-remote", type=int)
    a = parser.parse_args()
    if a.require_complete_files and not a.files_sums:
        parser.error("--require-complete-files requires --files-sums")
    if a.files_manifest_sha256 is not None and not a.files_sums:
        parser.error("--files-manifest-sha256 requires --files-sums")
    if a.verify_only and a.files_sums:
        parser.error("individual file checks require --dest")
    if a.verify_only and any(v is not None for v in (a.expect_records, a.expect_local, a.expect_remote)):
        parser.error("record counts require --dest")
    os.umask(0o077)
    try:
        print(json.dumps(restore(a), sort_keys=True))
    except (ValueError, tarfile.TarError, OSError, RuntimeError, sqlite3.Error,
            OverflowError, EOFError, IndexError, TypeError) as exc:
        # Do not print attacker-controlled member paths, registry text or payloads.
        message = str(exc) if isinstance(exc, Refusal) else type(exc).__name__
        print(json.dumps({"status": "REFUSED", "reason": message}), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
