#!/usr/bin/env python3
"""Verify a split local tar.zst and optionally publish a fresh, private directory.

No remote source, downloaded launcher, tar command, registry or credentials.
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
import subprocess
import sys
import tarfile
import tempfile
import unicodedata


BLOCK = 512
CHUNK = 1 << 20
GIB = 1 << 30
MAX_MANIFEST = 128 * 1024
MAX_PARTS = 128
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
BASENAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,159}")
ENTRY = re.compile(r"([0-9a-fA-F]{64})[ \t]+\*?([A-Za-z0-9][A-Za-z0-9._-]{0,159})")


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


def manifest(parent, sums):
    with local_file(parent, sums, MAX_MANIFEST) as (f, length):
        raw = f.read(MAX_MANIFEST + 1)
        require(len(raw) == length, "checksum file changed")
    entries = {}
    for line in raw.decode("ascii").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        match = ENTRY.fullmatch(line)
        require(match, "malformed checksum entry")
        digest, name = match.groups()
        require(name != sums and name not in entries, "duplicate or ambiguous checksum entry")
        entries[name] = digest.lower()
    whole = [name for name in entries if name.endswith(".tar.zst")]
    require(len(whole) == 1, "expected exactly one whole .tar.zst checksum")
    archive = whole[0]
    digest = entries.pop(archive)
    require(1 <= len(entries) <= MAX_PARTS, "invalid part count")
    pattern = re.compile(r"((?:" + re.escape(archive) + r"\.)?part[.-]?)([0-9]{1,6})")
    parts = []
    schemes = set()
    for name in entries:
        match = pattern.fullmatch(name)
        require(match, "invalid archive part name")
        prefix, ordinal = match.groups()
        schemes.add(prefix)
        parts.append((int(ordinal), name, entries[name]))
    parts.sort()
    numbers = [i for i, _, _ in parts]
    require(len(schemes) == 1 and numbers[0] in (0, 1)
            and numbers == list(range(numbers[0], numbers[0] + len(parts))),
            "parts must use one consecutive numbering scheme")
    return digest, parts


def assemble(parent, spool, expected, parts):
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
                spool.write(data)
                remaining -= len(data)
            require(not f.read(1), "part grew during read " + name)
        require(partial.hexdigest() == expected_part, "hash mismatch for part " + name)
        total += size
    require(whole.hexdigest() == expected, "whole archive hash mismatch")
    spool.flush()
    require(os.pread(spool.fileno(), 4, 0) == b"\x28\xb5\x2f\xfd", "expected a zstd frame")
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
        while True:
            chunk = self.pipe.read(CHUNK)
            if not chunk:
                break
            self.total += len(chunk)
            require(self.total <= MAX_EXPANDED and not chunk.strip(b"\0"), "unexpected trailing data")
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


def unpack(pipe, output):
    """Handle only explicit file types. Never call tarfile.extract or extractall."""
    reader = Reader(pipe)
    names, links = {}, []
    name_bytes = entries = files = payload = 0
    attributes = {}
    extensions = 0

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
            require(extensions <= 2 and 0 < header.size <= MAX_EXTENDED, "extension limit")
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

        require(kind in (tarfile.REGTYPE, tarfile.AREGTYPE, tarfile.DIRTYPE, tarfile.SYMTYPE),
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
        require(0 <= size <= MAX_FILE and (not (is_link or is_dir) or size == 0),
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
        elif is_link:
            require(len(links) < MAX_LINKS, "link limit")
            remember(name, "link")
            links.append((name, clean_path(target, link_base=parent)))
        else:
            remember(name, "file")
            files += 1
            payload += size
            require(payload <= MAX_EXPANDED, "payload limit")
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
    # All payload writes are over. Links can point only to known, direct files.
    for name, target in links:
        require(names.get(target) == "file", "link must target an internal regular file")
        if output:
            os.symlink(os.path.relpath(target, os.path.dirname(name) or "."), output / name)
    return {"files": files, "symlinks": len(links), "payload_bytes": payload, "tar_bytes": reader.total}


def decode(spool, output):
    with subprocess.Popen([ZSTD, "-d", "-q", "-c", "-M128MB"], stdin=spool,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                          cwd="/", env=ENV, close_fds=True) as child:
        try:
            result = unpack(child.stdout, output)
            require(child.wait(timeout=30) == 0, "zstd rejected archive")
            return result
        finally:
            if child.poll() is None:
                child.kill()


def publish(stage, dest):
    # Avoid the check-then-replace race, including a newly created empty directory.
    rename = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
    require(rename is not None, "atomic no-replace rename unavailable")
    rename.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint]
    rename.restype = ctypes.c_int
    require(rename(-100, os.fsencode(stage), -100, os.fsencode(dest), 1) == 0,
            "destination exists or atomic publication unavailable")


def restore(parts_dir, dest=None, sums="SHA256SUMS", verify_only=False, expected_sha256=None):
    require(sys.platform.startswith("linux") and hasattr(os, "O_NOFOLLOW"),
            "Linux descriptor support required")
    require(verify_only or dest is not None, "provide --dest or --verify-only")
    target = Path(dest) if dest is not None else None
    if target:
        require(target.name not in ("", ".", "..") and "\x00" not in target.name, "invalid destination")
    with directory(parts_dir) as parts, directory(target.parent if target else parts_dir) as parent:
        base = Path("/proc/self/fd") / str(parent)
        if not verify_only:
            require(not os.path.lexists(base / target.name), "destination exists")
        expected, chunks = manifest(parts, sums)
        if expected_sha256 is not None:
            require(isinstance(expected_sha256, str) and expected == expected_sha256.lower(),
                    "whole checksum disagrees with the independent pin")
        with tempfile.TemporaryDirectory(dir=base, prefix=".pocket-restore-") as tmp:
            stage = Path(tmp) / "body" if not verify_only else None
            with tempfile.TemporaryFile(dir=tmp) as spool:
                total = assemble(parts, spool, expected, chunks)
                if stage:
                    stage.mkdir(mode=0o700)
                summary = decode(spool, stage)
            if stage:
                publish(stage, base / target.name)
    return {"status": "VERIFIED" if verify_only else "RESTORED",
            "sha256": expected, "parts": len(chunks), "compressed_bytes": total,
            "executed": False, **summary}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parts-dir", required=True, type=Path)
    parser.add_argument("--dest", type=Path)
    parser.add_argument("--sums", default="SHA256SUMS")
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--expected-sha256", help="trusted whole compressed checksum from a separate source")
    try:
        report = restore(**vars(parser.parse_args(argv)))
    except Refused as exc:
        print("FAIL", exc, file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("FAIL interrupted", file=sys.stderr)
        return 130
    except (OSError, ValueError, tarfile.TarError, subprocess.SubprocessError, OverflowError):
        print("FAIL invalid archive, inaccessible path, insufficient space or unavailable zstd", file=sys.stderr)
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
