#!/usr/bin/env python3
"""Verify a split local tar.zst and optionally publish a fresh, private directory.

No remote source, downloaded launcher, tar command or credentials.
Read reports/RESTORE.md before using an archive from another workspace.
"""
from __future__ import annotations

import argparse
import contextlib
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sqlite3
from contextlib import closing
import subprocess
import sys
import tarfile
import tempfile
import unicodedata


BLOCK = 512
CHUNK = 1 << 20
GIB = 1 << 30
MAX_MANIFEST = 1 << 20
MAX_PARTS = 1000
MAX_PART = 2 * GIB
MAX_COMPRESSED = 96 * GIB
MAX_EXPANDED = 128 * GIB
MAX_FILE = 12 * GIB
MAX_ENTRIES = 1_500_000
MAX_NAMES = 192 * (1 << 20)
MAX_LINKS = 50000
MAX_EXTENDED = 65536
ZSTD = "/usr/bin/zstd"
ENV = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"}
BASENAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9._-]{0,230}")
ENTRY = re.compile(r"([0-9a-fA-F]{64})[ \t]+\*?([A-Za-z0-9_][A-Za-z0-9._-]{0,230})")


class Refused(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Refused(message)


@contextlib.contextmanager
def directory(path):
    path = Path(path)
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open(path.anchor or ".", flags)
    try:
        for name in path.parts[1:] if path.is_absolute() else path.parts:
            require(name != "..", "parent paths are unsupported")
            new = os.open(name, flags, dir_fd=fd)
            os.close(fd)
            fd = new
        yield fd
    finally:
        os.close(fd)


@contextlib.contextmanager
def local_file(parent, name, limit):
    require(BASENAME.fullmatch(name), "invalid input basename")
    try:
        initial = os.stat(name, dir_fd=parent, follow_symlinks=False)
        require(stat.S_ISREG(initial.st_mode) and initial.st_nlink == 1,
                "expected single-link regular input " + name)
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
    except OSError:
        raise Refused("missing or unreadable input " + name) from None
    with os.fdopen(fd, "rb") as file:
        meta = os.fstat(file.fileno())
        require(os.path.samestat(initial, meta) and stat.S_ISREG(meta.st_mode) and meta.st_nlink == 1,
                "changed input " + name)
        require(0 < meta.st_size <= limit, "invalid size for " + name)
        yield file, meta.st_size
        final = os.fstat(file.fileno())
        require(meta.st_ctime_ns == final.st_ctime_ns, "changed input " + name)


def manifest(parent, sums, pin):
    with local_file(parent, sums, MAX_MANIFEST) as (f, length):
        raw = f.read(MAX_MANIFEST + 1)
        require(len(raw) == length, "checksum file changed")
    actual = hashlib.sha256(raw).hexdigest()
    require(pin is None or pin.lower() == actual, "manifest SHA-256 mismatch")
    entries = {}
    for line in raw.decode("utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = ENTRY.fullmatch(line)
        require(match, "malformed checksum entry")
        digest, name = match.groups()
        require(name != sums and name not in entries, "duplicate or ambiguous checksum entry")
        entries[name] = digest.lower()
    whole = [name for name in entries if name.endswith((".tar.zst", ".tar.gz"))]
    require(len(whole) == 1, "expected exactly one whole .tar.zst or .tar.gz checksum")
    archive = whole[0]
    digest = entries.pop(archive)
    require(1 <= len(entries) <= MAX_PARTS, "invalid part count")
    pattern = re.compile(r"((?:" + re.escape(archive) + r"\.)?part[._-]?)([0-9]{1,9}|[a-z]{2,4})")
    parts = []
    schemes = set()
    for name in entries:
        match = pattern.fullmatch(name)
        require(match, "invalid archive part name")
        prefix, ordinal = match.groups()
        width = 0 if ordinal.isdigit() else len(ordinal)
        schemes.add((prefix, width))
        if width:
            index = 0
            for char in ordinal:
                index = index * 26 + ord(char) - ord("a")
        else:
            index = int(ordinal)
        parts.append((index, name, entries[name]))
    parts.sort()
    numbers = [i for i, _, _ in parts]
    require(len(schemes) == 1 and numbers[0] in ((0,) if width else (0, 1))
            and numbers == list(range(numbers[0], numbers[0] + len(parts))),
            "parts must use one consecutive numbering scheme")
    return actual, archive, digest, parts


def assemble(parent, spool, expected, parts, gzip=False):
    """Read each input exactly once. Never expose an assembled archive pathname."""
    whole = hashlib.sha256()
    total = 0
    for _, name, expected_part in parts:
        partial = hashlib.sha256()
        with local_file(parent, name, MAX_PART) as (f, size):
            require(total + size <= MAX_COMPRESSED, "compressed archive limit")
            remaining = size
            while remaining:
                data = f.read(min(remaining, CHUNK))
                require(data, "short read for part " + name)
                partial.update(data)
                whole.update(data)
                if spool is not None:
                    spool.write(data)
                remaining -= len(data)
            require(not f.read(1), "part grew during read " + name)
        require(partial.hexdigest() == expected_part, "hash mismatch for part " + name)
        total += size
    require(whole.hexdigest() == expected, "whole-archive hash mismatch")
    if spool is None:
        return total
    spool.flush()
    magic = b"\x1f\x8b" if gzip else b"\x28\xb5\x2f\xfd"
    require(os.pread(spool.fileno(), len(magic), 0) == magic, "unexpected archive format")
    spool.seek(0)
    return total


class Reader:
    """Only bounded requests may reach the decompressor's stdout."""
    def __init__(self, pipe):
        self.pipe = pipe
        self.total = 0

    def read(self, size):
        require(0 <= size <= CHUNK, "unbounded read")
        data = self.pipe.read(size)
        self.total += len(data)
        require(self.total <= MAX_EXPANDED, "expanded archive limit")
        require(len(data) == size, "truncated archive")
        return data

    def padding(self, size):
        require(not self.read((-size) % BLOCK).strip(b"\0"), "invalid tar padding")

    def finish(self):
        require(self.read(BLOCK) == bytes(BLOCK), "missing second end block")
        padding = 0
        while True:
            chunk = self.pipe.read(CHUNK)
            if not chunk:
                break
            self.total += len(chunk)
            padding += len(chunk)
            require(padding <= (16 << 20) and self.total <= MAX_EXPANDED and not chunk.strip(b"\0"), "unexpected trailing data")
        require(self.total % BLOCK == 0, "partial trailing block")


def pax(data):
    """Read a bounded per-file POSIX extension. Other metadata is discarded."""
    attributes = {}
    while data:
        prefix, split, _ = data.partition(b" ")
        require(split and len(prefix) <= 6 and prefix.isdigit(), "invalid PAX record")
        size = int(prefix)
        require(len(prefix) + 3 < size <= len(data) and data[size-1] == 10, "invalid PAX length")
        key, sep, value = data[len(prefix)+1:size-1].partition(b"=")
        require(sep and key in {b"path", b"linkpath", b"size", b"mtime", b"atime", b"ctime",
                                b"uid", b"gid", b"uname", b"gname", b"comment"}
                and key not in attributes, "unsupported or duplicate PAX key")
        attributes[key] = value.decode("utf-8")
        data = data[size:]
    return attributes


def clean_path(raw, *, link_base=None):
    require(raw and len(raw.encode("utf-8")) <= 2048 and not raw.startswith("/")
            and "\\" not in raw and ":" not in raw
            and all(unicodedata.category(c) not in {"Cc", "Cf", "Cs"} for c in raw),
            "invalid archive path")
    parts = [] if link_base is None else list(link_base)
    for name in raw.split("/"):
        if name == ".":
            continue
        if name == "..":
            require(link_base is not None and parts, "path outside restore root")
            parts.pop()
            continue
        require(name and len(name.encode("utf-8")) <= 255, "invalid archive component")
        parts.append(name)
        require(len(parts) <= 64, "archive path too deep")
    return "/".join(parts)


def unpack(pipe, output, compat, max_bytes, max_members):
    """Handle only explicit file types. Never call tarfile.extract or extractall."""
    reader = Reader(pipe)
    names, links = {}, []
    name_bytes = entries = files = payload = 0
    attributes = {}
    extensions = members = hardlinks = 0

    def remember(name, kind):
        nonlocal name_bytes
        name_bytes += len(name.encode("utf-8"))
        require(len(names) < MAX_ENTRIES and name_bytes <= MAX_NAMES, "path inventory limit")
        names[name] = kind

    while True:
        block = reader.read(BLOCK)
        if block == bytes(BLOCK):
            require(not extensions, "dangling archive extension")
            reader.finish()
            break
        header = tarfile.TarInfo.frombuf(block, "utf-8", "strict")
        entries += 1
        require(entries <= MAX_ENTRIES and header.size >= 0, "invalid member count or size")
        kind = header.type
        if kind in (tarfile.XHDTYPE, tarfile.GNUTYPE_LONGNAME, tarfile.GNUTYPE_LONGLINK):
            extensions += 1
            require(extensions <= 2 and 0 < header.size <= MAX_EXTENDED, "metadata extension limit")
            data = reader.read(header.size)
            reader.padding(header.size)
            if kind == tarfile.XHDTYPE:
                extra = pax(data)
            else:
                key = b"path" if kind == tarfile.GNUTYPE_LONGNAME else b"linkpath"
                extra = {key: data.rstrip(b"\0").decode("utf-8")}
            require(not (attributes.keys() & extra.keys()), "duplicate archive extension")
            attributes.update(extra)
            continue

        members += 1
        require(members <= max_members, "too many members")
        is_hardlink = kind == tarfile.LNKTYPE
        require((compat and is_hardlink) or kind in (
                    tarfile.REGTYPE, tarfile.AREGTYPE, tarfile.DIRTYPE, tarfile.SYMTYPE),
                "hard links, devices and special members are unsupported")
        is_dir = kind == tarfile.DIRTYPE
        is_link = kind == tarfile.SYMTYPE
        raw = attributes.get(b"path", header.name)
        name = clean_path(raw.rstrip("/") if is_dir else raw)
        target = attributes.get(b"linkpath", header.linkname)
        size = header.size
        if b"size" in attributes:
            require(re.fullmatch("[0-9]{1,12}", attributes[b"size"]), "invalid PAX size")
            size = int(attributes[b"size"])
        attributes = {}
        extensions = 0
        require(0 <= size <= MAX_FILE and (not (is_link or is_dir or is_hardlink) or size == 0),
                "invalid or oversized member")
        require(name or is_dir, "empty member name")
        require(name not in names or (is_dir and names[name] == "implicit"),
                "duplicate or conflicting member")
        parent = []
        for component in name.split("/")[:-1]:
            parent.append(component)
            ancestor = "/".join(parent)
            if ancestor not in names:
                remember(ancestor, "implicit")
                if output:
                    (output / ancestor).mkdir(mode=0o700)
            require(names[ancestor] in {"directory", "implicit"}, "non-directory ancestor")
        if is_dir:
            if name not in names:
                remember(name, "directory")
                if output and name:
                    (output / name).mkdir(mode=0o700)
            else:
                names[name] = "directory"
        elif is_hardlink:
            hardlinks += 1
            require(hardlinks + len(links) <= MAX_LINKS, "link limit")
            source = clean_path(target)
            require(names.get(source) == "file", "hard link target must be an earlier regular file")
            remember(name, "hardlink")
            if output:
                os.link(output / source, output / name, follow_symlinks=False)
        elif is_link:
            require(hardlinks + len(links) < MAX_LINKS, "link limit")
            remember(name, "link")
            components = target.split("/")
            while components and components[0] in {".", ".."}:
                components.pop(0)
            require(".." not in components, "unsafe relative symlink")
            links.append((name, clean_path(target, link_base=parent)))
        else:
            remember(name, "file")
            files += 1
            payload += size
            require(payload <= min(MAX_EXPANDED, max_bytes), "storage limit")
            handle = (os.fdopen(os.open(output / name, os.O_CREAT | os.O_WRONLY | os.O_EXCL |
                                       os.O_NOFOLLOW, 0o600), "wb")
                      if output else contextlib.nullcontext())
            with handle as out:
                remaining = size
                while remaining:
                    chunk = reader.read(min(CHUNK, remaining))
                    if out:
                        out.write(chunk)
                    remaining -= len(chunk)
            reader.padding(size)
    require(files > 0, "no regular files")
    # Payload writes are complete. Only direct in-tree regular files qualify.
    for name, target in links:
        require(names.get(target) == "file", "link must target an internal regular file")
        if output:
            os.symlink(os.path.relpath(target, os.path.dirname(name) or "."), output / name)
    return {"files": files, "symlinks": len(links), "payload_bytes": payload, "tar_bytes": reader.total,
            "members": members, "links": len(links) + hardlinks, "file_bytes": payload}


def decode(spool, output, gzip, compat, max_bytes, max_members):
    command = ["/usr/bin/gzip", "-dc"] if gzip else [ZSTD, "-d", "-q", "-c", "-M128MB"]
    with subprocess.Popen(command, stdin=spool,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          cwd="/", env=ENV, close_fds=True) as child:
        try:
            result = unpack(child.stdout, output, compat, max_bytes, max_members)
            require(child.wait(timeout=30) == 0, "decoder rejected archive")
            return result
        finally:
            if child.poll() is None:
                child.kill()


def regular(path):
    """Never follow a final symlink or block opening a substituted pipe."""
    require(stat.S_ISREG(path.lstat().st_mode), "expected a regular input file")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, "changed input or linked file")
    except BaseException:
        os.close(fd)
        raise
    return os.fdopen(fd, "rb")


def sums_line(line):
    match = re.fullmatch(r"([a-fA-F0-9]{64})[ \t]+\*?(.+)", line)
    require(match, "invalid SHA256SUMS line")
    return match[2], match[1].lower()


def check_files(directory, name, root, limit):
    """Check a separate, trusted list of individual files relative to the body."""
    require(BASENAME.fullmatch(name), "use a file manifest inside --parts-dir")
    checks = 0
    digest = hashlib.sha256()
    # Keep duplicate detection off the Python heap even for large manifests.
    with regular(directory / name) as source, closing(
            sqlite3.connect(root.parent / "checked.sqlite")) as db:
        db.execute("CREATE TABLE seen(path TEXT PRIMARY KEY) WITHOUT ROWID")
        while raw := source.readline(4352):
            digest.update(raw)
            require(source.tell() <= (512 << 20), "file manifest too large")
            require(len(raw) < 4352, "oversized file manifest line")
            line = raw.decode("utf-8").rstrip("\r\n")
            if not line.strip() or line.startswith("#"):
                continue
            checks += 1
            require(checks <= limit, "file manifest exceeds member budget")
            member, expected = sums_line(line)
            path = Path(clean_path(member))
            try:
                db.execute("INSERT INTO seen VALUES (?)", (str(path),))
            except sqlite3.IntegrityError:
                raise Refused(f"duplicate file check {checks}") from None
            item = root / path
            require(item.resolve(strict=True) == item, f"link in file check {checks}")
            measured = hashlib.sha256()
            with regular(item) as f:
                while block := f.read(CHUNK):
                    measured.update(block)
            require(measured.hexdigest() == expected, f"hash mismatch file check {checks}")
    require(checks, "empty file manifest")
    return {"listed_files": checks, "file_manifest_sha256": digest.hexdigest()}


def check_registry(root, expected):
    path = root / "index/catalog.sqlite"
    require(path.resolve(strict=True) == path and path.is_file(), "not a regular registry")
    require(not any(os.path.lexists(str(path) + suffix) for suffix in ("-wal", "-journal")),
            "snapshot registry must be checkpointed")
    require(path.stat().st_nlink == 1, "linked registry")
    require(path.stat().st_size <= (512 << 20), "registry exceeds 512 MiB")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        db.execute("PRAGMA trusted_schema=OFF")
        if hasattr(db, "setlimit"):
            db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 16 << 20)
        budget = iter(range(1000))
        db.set_progress_handler(lambda: next(budget, None) is None, 100000)
        db.execute("PRAGMA query_only=ON")
        require(db.execute("SELECT type FROM pragma_table_list "
                           "WHERE schema='main' AND name='records'").fetchone() == ("table",),
                "missing records table")
        counts = db.execute("SELECT count(*), count(DISTINCT idx), "
                            "count(*) FILTER(WHERE kind='local'), "
                            "count(*) FILTER(WHERE kind='remote') FROM records").fetchone()
        require(counts[0] == counts[1], "duplicate or missing record IDs")
        result = dict(zip(("total", "local", "remote"), (counts[0], counts[2], counts[3])))
        for key, value in expected.items():
            if value is not None:
                require(result[key] == value, f"registry {key} count mismatch")
        return result


def publish(stage, dest):
    # Avoid the check-then-replace race, including a newly created empty directory.
    rename = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
    require(rename is not None, "atomic no-replace rename unavailable")
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    require(rename(-100, os.fsencode(stage), -100, os.fsencode(dest), 1) == 0,
            "destination exists or atomic publication unavailable")


def restore(parts_dir, dest=None, sums="SHA256SUMS", verify_only=False, expected_sha256=None,
            manifest_sha256=None, files_sums=None, expect_records=None, expect_local=None,
            expect_remote=None, hash_only=False, allow_internal_hardlinks=False,
            max_bytes=128 << 30, max_members=1_500_000):
    require(sys.platform.startswith("linux") and hasattr(os, "O_NOFOLLOW"),
            "Linux descriptor support required")
    require(not (hash_only and (dest is not None or verify_only)), "ambiguous operating mode")
    require(hash_only or verify_only or dest is not None, "provide --dest or a verification mode")
    require(0 < max_bytes <= MAX_EXPANDED and 0 < max_members <= MAX_ENTRIES, "invalid limits")
    checks = {"total": expect_records, "local": expect_local, "remote": expect_remote}
    check_db = any(v is not None for v in checks.values())
    require(not (hash_only or verify_only) or (files_sums is None and not check_db),
            "file and registry checks require full restore")
    target = Path(dest) if dest is not None else None
    if target:
        require(target.name not in ("", ".", "..") and "\x00" not in target.name, "invalid destination")
    with directory(parts_dir) as parts, directory(target.parent if target else parts_dir) as parent:
        base = Path("/proc/self/fd") / str(parent)
        if target and not verify_only:
            require(not os.path.lexists(base / target.name), "destination exists")
        pin, archive, expected, chunks = manifest(parts, sums, manifest_sha256)
        gzip = archive.endswith(".gz")
        if expected_sha256 is not None:
            require(isinstance(expected_sha256, str) and expected == expected_sha256.lower(),
                    "whole checksum disagrees with the independent pin")
        report = dict(manifest_sha256=pin, archive_sha256=expected, sha256=expected,
                      parts=len(chunks), activated=False, executed=False)
        if hash_only:
            size = assemble(parts, None, expected, chunks, gzip)
            return dict(report, status="VERIFIED_DIGESTS", compressed_bytes=size, archive_bytes=size)
        with tempfile.TemporaryDirectory(dir=base, prefix=".pocket-restore-") as tmp:
            stage = Path(tmp) / "body" if not verify_only else None
            with tempfile.TemporaryFile(dir=tmp) as spool:
                total = assemble(parts, spool, expected, chunks, gzip)
                if stage:
                    stage.mkdir(mode=0o700)
                summary = decode(spool, stage, gzip, allow_internal_hardlinks, max_bytes, max_members)
            if stage:
                root = stage.resolve(strict=True)
                if files_sums is not None:
                    summary.update(check_files(Path("/proc/self/fd") / str(parts), files_sums, root, max_members))
                if check_db:
                    summary["registry"] = check_registry(root, checks)
                publish(stage, base / target.name)
    return dict(report, status="VERIFIED" if verify_only else "RESTORED_QUARANTINED",
                compressed_bytes=total, archive_bytes=total, **summary)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--parts-dir", required=True, type=Path)
    parser.add_argument("--dest", type=Path)
    parser.add_argument("--sums", default="SHA256SUMS")
    parser.add_argument("--manifest-sha256")
    parser.add_argument("--expected-sha256", help="independent SHA-256 of the compressed archive")
    parser.add_argument("--verify-only", action="store_true", help="verify checksums, decode and inspect members")
    parser.add_argument("--hash-only", action="store_true", help="verify checksums only, no decoder")
    parser.add_argument("--allow-internal-hardlinks", action="store_true",
                        help="allow hard links to earlier ordinary in-tree files")
    parser.add_argument("--files-sums")
    parser.add_argument("--max-bytes", type=int, default=MAX_EXPANDED)
    parser.add_argument("--max-members", type=int, default=MAX_ENTRIES)
    for flag in ("records", "local", "remote"):
        parser.add_argument("--expect-" + flag, type=int)
    try:
        report = restore(**vars(parser.parse_args(argv)))
    except KeyboardInterrupt:
        print(json.dumps(dict(status="INTERRUPTED")), file=sys.stderr)
        return 130
    except (OSError, ValueError, tarfile.TarError, subprocess.SubprocessError,
            sqlite3.Error, RuntimeError, OverflowError, EOFError, IndexError, TypeError) as exc:
        reason = str(exc) if isinstance(exc, Refused) else type(exc).__name__
        print(json.dumps(dict(status="REFUSED", reason=reason)), file=sys.stderr)
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
