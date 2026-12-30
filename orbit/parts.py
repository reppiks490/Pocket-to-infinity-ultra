"""Inspect the December snapshot index and optional local bytes, with no network I/O."""
from collections import Counter, defaultdict
from contextlib import contextmanager
from datetime import datetime, timezone
from hashlib import sha256
import os
from pathlib import Path
import re
import stat

SNAPSHOT = "snapshot-20261230T021838Z"
ARCHIVE = "pocket-archive.tar.zst"
PIN = "8372747c24e623d11dc57e05561082c39f74b6a2387a3e4b55e51f608d0c4bc7"
COUNT, SIZE = 501, 50 * 1024 * 1024
OLD_COUNT = 13
LINK = re.compile(
    r"- pocket-archive\.tar\.zst\.part([0-9]{4}) "
    r"\(expires ([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\+00:00|Z))\): "
    r"https://muse\.ai/([A-Za-z0-9_./~-]{1,512})(?:\?[^\s#]{1,1024})?"
)


def _need(value):
    if not value:
        raise ValueError("Invalid snapshot input")


def _ranges(indices):
    result = []
    for i in sorted(indices):
        if result and i == result[-1][1] + 1:
            result[-1][1] = i
        else:
            result.append([i, i])
    return [f"{a:04}" if a == b else f"{a:04}-{b:04}" for a, b in result]


def _stamp(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_size, s.st_mtime_ns, s.st_ctime_ns)


@contextmanager
def _directory(path):
    _need(hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY"))
    path = Path(path).absolute()
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_DIRECTORY
    fd = os.open(path.anchor, flags)
    try:
        for component in path.parts[1:]:
            nxt = os.open(component, flags, dir_fd=fd)
            os.close(fd)
            fd = nxt
        base = _stamp(os.fstat(fd))
        yield fd
        _need(_stamp(os.fstat(fd)) == base == _stamp(path.stat(follow_symlinks=False)))
    finally:
        os.close(fd)


def _stat(fd, name):
    return os.stat(name, dir_fd=fd, follow_symlinks=False)


def _stream(fd, name, lo, hi, consume):
    before = _stat(fd, name)
    _need(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and lo <= before.st_size <= hi)
    stamp = _stamp(before)
    file = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    try:
        _need(_stamp(os.fstat(file)) == stamp)
        remaining = before.st_size
        while remaining:
            chunk = os.read(file, min(1 << 20, remaining))
            _need(chunk)
            consume(chunk)
            remaining -= len(chunk)
        _need(not os.read(file, 1))
        _need(stamp == _stamp(os.fstat(file)) == _stamp(_stat(fd, name)))
    finally:
        os.close(file)
    return stamp


def _text(path):
    data = bytearray()
    with _directory(path.parent) as fd:
        _stream(fd, path.name, 1, 2_000_000, data.extend)
    return data.decode("utf-8")


def _links(text):
    ids, targets, expires = Counter(), defaultdict(set), []
    bad = 0
    for line in text.splitlines():
        if not line.lstrip().startswith("- pocket-archive.tar.zst.part"):
            continue
        match = LINK.fullmatch(line)
        if not match or int(match[1]) >= COUNT or len(expires) >= 2 * COUNT:
            bad += 1
            continue
        if set(match[3].split("/")) & {"", ".", ".."}:
            bad += 1
            continue
        try:
            date = datetime.fromisoformat(match[2].replace("Z", "+00:00"))
        except ValueError:
            bad += 1
            continue
        index = int(match[1])
        ids[index] += 1
        targets[match[3]].add(index)
        expires.append(date)
    now = datetime.now(timezone.utc)
    duplicate_ids = _ranges(i for i, n in ids.items() if n > 1)
    duplicates = [_ranges(group) for group in targets.values() if len(group) > 1]
    announced = re.findall(r"Linked so far: ([0-9]{1,4})/([0-9]{1,4})\.", text)
    snapshots = re.findall(r"^Snapshot \x60([^\x60\n]+)\x60", text, re.M)
    hashes = re.findall(r"whole-archive SHA-256 = \x60([^\x60\n]+)\x60", text)
    layout = re.findall(r"([0-9]{1,4}) chunks of ([0-9]{1,4})MiB", text)
    matches = (snapshots == [SNAPSHOT] and hashes == [PIN] and layout == [(str(COUNT), "50")] and
               announced == [(str(len(ids)), str(COUNT))])
    missing = set(range(COUNT)) - ids.keys()
    valid = matches and not (bad or duplicates or duplicate_ids)
    expiry = lambda t: t.isoformat().replace("+00:00", "Z") if t else None
    return dict(count=len(ids), missing=_ranges(missing), duplicate_indices=duplicate_ids,
                duplicate_targets=duplicates, malformed=bad, header_matches=matches, valid=valid,
                expired=sum(d <= now for d in expires), contiguous_prefix=min(missing, default=COUNT),
                earliest_expiry_utc=expiry(min(expires, default=None)),
                latest_expiry_utc=expiry(max(expires, default=None)))


def _manifest(text):
    whole, old = [], []
    for line in text.splitlines():
        match = re.fullmatch(r"([0-9a-f]{64}) [ *]pocket-archive\.tar\.zst(?:\.part([0-9]{3}))?", line)
        _need(match)
        if match[2] is None:
            whole.append(match[1])
        else:
            old.append(int(match[2]))
    return dict(older_parts=len(old), whole_matches=whole == [PIN],
                older_indices_match=sorted(old) == list(range(OLD_COUNT)),
                usable_per_chunk_checksums=0)


def _local(parts):
    expected = {f"{ARCHIVE}.part{i:04}": i for i in range(COUNT)}
    seen, stamps = set(), {}
    digest = sha256()
    size = 0
    with _directory(parts) as fd:
        with os.scandir(fd) as names:
            for n, item in enumerate(names, 1):
                _need(n <= 4096)
                if item.name.startswith(ARCHIVE + ".part"):
                    _need(item.name in expected)
                    seen.add(expected[item.name])
        for name, i in expected.items():
            if i in seen:
                # The snapshot has no exact length for the final chunk. The whole pin binds it.
                stamp = _stream(fd, name, 1 if i == COUNT - 1 else SIZE, SIZE, digest.update)
                stamps[name] = stamp
                size += stamp[4]
        for name, old in stamps.items():
            _need(old == _stamp(_stat(fd, name)))
    complete = len(seen) == COUNT
    observed = digest.hexdigest() if seen else None
    return dict(count=len(seen), missing=_ranges(set(range(COUNT)) - seen), bytes=size,
                observed_sha256=observed, digest_scope="whole" if complete else "present_parts_in_order",
                verified=complete and observed == PIN)


def inspect(root: Path, parts: Path | None = None):
    """Return only fixed metadata, counts, ranges, times and digests. Never emit paths or links."""
    report = dict(status="UNAVAILABLE", snapshot=SNAPSHOT, expected_parts=COUNT,
                  expected_sha256=PIN, chunk_bytes=SIZE, links=None, manifest=None, local=None,
                  restored=False, executed=False, network_calls=0)
    errors = []
    for key, action in (("links", lambda: _links(_text(Path(root) / "ACCESS.md"))),
                        ("manifest", lambda: _manifest(_text(Path(root) / "snapshot" / "SHA256SUMS"))),
                        ("local", lambda: _local(parts))):
        if key == "local" and parts is None:
            continue
        try:
            report[key] = action()
        except FileNotFoundError:
            errors.append(key + "_unavailable")
        except (OSError, ValueError, OverflowError, TypeError, NotImplementedError):
            errors.append(key + "_invalid")
    links, manifest, local = report["links"], report["manifest"], report["local"]
    if links and not links["valid"]:
        errors.append("links_invalid")
    if manifest and not (manifest["whole_matches"] and manifest["older_indices_match"]):
        errors.append("manifest_invalid")
    report["issues"] = errors
    if local and local["digest_scope"] == "whole" and not local["verified"]:
        report["status"] = "HASH_MISMATCH"
    elif errors:
        if any(e.endswith("_invalid") for e in errors):
            report["status"] = "INVALID"
    elif local:
        report["status"] = "VERIFIED" if local["verified"] else "INCOMPLETE"
    elif links["missing"] or links["expired"]:
        report["status"] = "INCOMPLETE"
    else:
        report["status"] = "READY_FOR_LOCAL_CHECK"
    return report
