"""Read a quiescent catalog or the fixed Pocket snapshot without unpacking a tree."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tarfile

SNAPSHOT = "snapshot-20261230T021838Z"
ARCHIVE_SHA = "8372747c24e623d11dc57e05561082c39f74b6a2387a3e4b55e51f608d0c4bc7"
FILE = "pocket-archive.tar.zst"
PART_SIZE = 50 * 1024 * 1024
PART_COUNT = 501
SQLITE_LIMIT = 128 * 1024 * 1024
CHUNK = 2 * 1024 * 1024


class Refusal(Exception):
    """Only constant error messages or bounded internal indices may be returned."""


def require(ok, error):
    if not ok:
        raise Refusal(error)


def identity(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


@contextmanager
def ordinary(path, cap):
    # Use an open handle throughout verification and subsequent use.
    st = path.lstat()
    require(stat.S_ISREG(st.st_mode) and 0 < st.st_size <= cap, "invalid file type or size")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "rb") as src:
        require(identity(os.fstat(src.fileno())) == identity(st), "source changed before reading")
        yield src
        require(identity(os.fstat(src.fileno())) == identity(st) == identity(path.lstat()),
                "source changed during read")


def no_sidecars(path):
    for suffix in ("-journal", "-wal", "-shm"):
        require(not os.path.lexists(str(path) + suffix), "use a clean standalone catalog")


def local_catalog(path):
    no_sidecars(path)
    with ordinary(path, SQLITE_LIMIT) as f:
        raw = f.read(SQLITE_LIMIT + 1)
    no_sidecars(path)
    return raw, {"kind": "standalone_catalog"}


def read_manifest(path):
    """Strict, unordered optional check of the 501-part (four digit) split."""
    with ordinary(path, 1024 * 1024) as f:
        lines = f.read().decode("ascii").splitlines()
    entries = {}
    for line in lines:
        match = re.fullmatch(r"([0-9a-fA-F]{64})[ \t]+\*?(pocket-archive\.tar\.zst(?:\.part[0-9]{4})?)", line)
        require(match and match[2] not in entries, "invalid or duplicate split manifest entry")
        entries[match[2]] = match[1].lower()
    require(entries.pop(FILE, "") == ARCHIVE_SHA, "manifest does not match the pinned snapshot")
    names = [f"{FILE}.part{i:04d}" for i in range(PART_COUNT)]
    require(set(entries) == set(names), "missing or unexpected split manifest entry")
    return [entries[n] for n in names]


def verify_bytes(src, expected_sha, count, size, hashes=None):
    """Hash consecutive slices and the complete stream before interpreting bytes."""
    require(hashes is None or len(hashes) == count, "invalid slice count")
    full = hashlib.sha256()
    sizes = []
    part_hashes = []
    for idx in range(count):
        part = hashlib.sha256()
        n = 0
        while n < size:
            block = src.read(min(CHUNK, size - n))
            if not block:
                break
            n += len(block)
            full.update(block)
            part.update(block)
        require(n == size or (idx == count - 1 and n > 0), f"short part {idx:04d}")
        require(hashes is None or hashes[idx] == part.hexdigest(), f"part digest mismatch {idx:04d}")
        part_hashes.append(part.hexdigest())
        sizes.append(n)
    require(not src.read(1), "extra archive bytes")
    require(full.hexdigest() == expected_sha, "whole archive digest mismatch")
    manifest = [f"{expected_sha}  {FILE}"]
    manifest.extend(f"{h}  {FILE}.part{i:04d}" for i, h in enumerate(part_hashes))
    return {"compressed_bytes": sum(sizes), "sha256": full.hexdigest(), "slices": count,
            "slice_bytes": size, "final_slice_bytes": sizes[-1], "compared_slices": count if hashes else 0,
            "canonical_sums_sha256": hashlib.sha256(("\n".join(manifest) + "\n").encode()).hexdigest()}


HISTORY_PIN = "9c635a2a9c85d6c112ca76bcdfa74420f1b9cdd6cc44b59271c1dcd542df8282"


def board_history():
    with ordinary(Path(__file__).resolve().with_name("history.json"), 64 * 1024) as f:
        data = f.read()
    require(hashlib.sha256(data).hexdigest() == HISTORY_PIN, "historical comparison has changed")
    return json.loads(data)


def catalog_from_tar(stream, directory_keys=None, inspector=None):
    """Sequential tar member selection. No filesystem extraction or link traversal."""
    db = None
    total = 0
    members = 0
    frontier_prefix = "references/installed/frontier/"
    frontier_seen = set()
    frontier_with_files = set()
    directory_keys = directory_keys or {}
    # A small read buffer keeps sequential header skipping linear on archives
    # containing many tiny files. Large buffers cause repeated remainder copies.
    with tarfile.open(fileobj=stream, mode="r|", bufsize=64 * 1024, errorlevel=2) as tar:
        for member in tar:
            members += 1
            total += member.size
            require(0 <= member.size and total <= 100 * 1024**3 and members <= 4_000_000,
                    "archive inventory limit")
            name = member.name
            while name.startswith("./"):
                name = name[2:]
            if name.startswith(frontier_prefix):
                label, sep, rest = name[len(frontier_prefix):].partition("/")
                if label and label not in (".", ".."):
                    frontier_seen.add(label)
                    if sep and rest and member.isreg() and member.size > 0:
                        frontier_with_files.add(label)
                    require(len(frontier_seen) <= 20000, "frontier inventory limit")
                    if inspector:
                        inspector.observe(tar, member, label, rest)
            # Only accept a literal name. Reject alternate spellings and sidecars.
            compact = "/".join(x for x in name.replace("\\", "/").split("/") if x not in ("", "."))
            if compact in ("index/catalog.sqlite-journal", "index/catalog.sqlite-wal", "index/catalog.sqlite-shm"):
                raise Refusal("catalog in archive has sidecars")
            if compact == "index":
                require(member.isdir(), "index is not a directory")
            if compact == "index/catalog.sqlite":
                require(name == compact and db is None and member.isreg() and member.sparse is None
                        and not member.linkname and 0 < member.size <= SQLITE_LIMIT,
                        "ambiguous or unsupported archived catalog")
                with tar.extractfile(member) as f:
                    db = f.read(SQLITE_LIMIT + 1)
                require(len(db) == member.size, "truncated archived catalog")
            # Stream mode on Python <3.13 still retains metadata unless released.
            tar.members.clear()
    require(db is not None, "no standalone catalog in snapshot")
    seen = {hashlib.sha256(n.encode("utf8", "surrogateescape")).hexdigest() for n in frontier_seen}
    contents = {hashlib.sha256(n.encode("utf8", "surrogateescape")).hexdigest() for n in frontier_with_files}
    return db, {"members_seen": members, "declared_payload_bytes": total,
                "frontier_paths": {"directory_names_observed": len(seen),
                                   "with_nonempty_regular_files": len(contents),
                                   "wave2_compared": len(directory_keys),
                                   "wave2_names_present": sum(h in seen for h in directory_keys.values()),
                                   "wave2_with_nonempty_files": sum(h in contents for h in directory_keys.values())}}


def snapshot(path, sums=None):
    hashes = read_manifest(sums) if sums else None
    with ordinary(path, PART_COUNT * PART_SIZE) as src:
        verified = verify_bytes(src, ARCHIVE_SHA, PART_COUNT, PART_SIZE, hashes)
        src.seek(0)
        # No path from the archive or its manifest is ever supplied to the OS.
        # Feed a fixed decoder from the same verified descriptor.
        env = {"PATH": "/usr/bin:/bin", "LANG": "C"}
        with subprocess.Popen(["zstd", "-q", "-d", "-c", "-M256MB"], stdin=src,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, env=env) as decoder:
            try:
                from frontier import ManifestEvidence
                history = board_history()["frontier_wave_2"]
                inspector = ManifestEvidence(history)
                raw, stats = catalog_from_tar(decoder.stdout, history["directory_keys"], inspector)
                stats["worktree_check"] = inspector.results()
                while block := decoder.stdout.read(CHUNK):
                    require(not block.strip(b"\x00"), "nonzero archive trailer")
                require(decoder.wait() == 0, "zstd stream failed")
            finally:
                if decoder.poll() is None:
                    decoder.kill()
                decoder.wait()
    return raw, {"kind": "pinned_snapshot", "id": SNAPSHOT, **verified, **stats}
