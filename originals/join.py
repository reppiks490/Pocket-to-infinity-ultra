"""Re-create the exact original ZIP from GitHub parts in the same directory.
Use Python 3.10 or later. No network or dependencies. Never replaces a file.
Example: python3 -I -B join.py Pocket-Infinity-1173-4c260e1d2526.zip.parts.json
"""
from pathlib import Path
import hashlib
import json
import sys
from zipfile import ZipFile


def require(ok):
    if not ok:
        raise ValueError("Bundle verification failed. Check the part names, sizes and SHA-256 digests.")


def verify(entry, sink=None):
    name = entry["file"]
    require(isinstance(name, str) and name.startswith("Pocket-Infinity-") and
            name.endswith(".zip") and Path(name).name == name and "\\" not in name and ":" not in name)
    all_hash = hashlib.sha256()
    total = 0
    for i, part in enumerate(entry["parts"], 1):
        expected = f"{name}.part-{i:02d}"
        require(part["file"] == expected)
        src = root / expected
        require(src.is_file() and not src.is_symlink() and src.stat().st_size == part["bytes"])
        digest = hashlib.sha256()
        with src.open("rb") as stream:
            while block := stream.read(1024 * 1024):
                all_hash.update(block)
                digest.update(block)
                total += len(block)
                if sink:
                    sink.write(block)
        require(digest.hexdigest() == part["sha256"])
    require(total == entry["bytes"] and all_hash.hexdigest() == entry["sha256"])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    spec = Path(sys.argv[1])
    root = spec.resolve().parent
    require(not spec.is_symlink() and spec.stat().st_size < 16384)
    record = json.loads(spec.read_bytes())
    verify(record)
    out = root / record["file"]
    with out.open("xb") as dest:
        verify(record, dest)
    with ZipFile(out) as z:
        require(z.testzip() is None)
    print(out.name, out.stat().st_size, record["sha256"], "verified")
