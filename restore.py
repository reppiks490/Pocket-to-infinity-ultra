#!/usr/bin/env python3
"""Restore Pocket to Infinity body from GitHub Release parts.

Downloads parts listed in SHA256SUMS (local file or release asset),
verifies per-part SHA-256, reassembles, verifies whole-archive hash,
only then unpacks. Fails closed naming the exact bad part.
Usage: python3 restore.py --parts-dir DIR --dest DIR [--sums SHA256SUMS]
Parts must already be downloaded (gh release download) into --parts-dir;
this script never handles credentials.
"""
import argparse, hashlib, pathlib, subprocess, sys

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--parts-dir", required=True)
    ap.add_argument("--dest", required=True)
    ap.add_argument("--sums", default="SHA256SUMS")
    a = ap.parse_args()
    parts_dir, dest = pathlib.Path(a.parts_dir), pathlib.Path(a.dest)
    sums = {}
    for line in (parts_dir / a.sums).read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        digest, name = line.split(None, 1)
        sums[name.lstrip("*")] = digest
    part_names = sorted(n for n in sums if ".part" in n)
    whole = [n for n in sums if ".part" not in n]
    if not part_names:
        sys.exit("FAIL: no parts listed in SHA256SUMS")
    for name in part_names:
        p = parts_dir / name
        if not p.exists():
            sys.exit(f"FAIL: missing part {name}")
        if sha256(p) != sums[name]:
            sys.exit(f"FAIL: hash mismatch part {name} — re-download only this part")
    archive = parts_dir / "pocket-archive.tar.zst"
    with open(archive, "wb") as out:
        for name in part_names:
            out.write((parts_dir / name).read_bytes())
    if whole and sha256(archive) != sums[whole[0]]:
        sys.exit("FAIL: whole-archive hash mismatch — do not unpack")
    dest.mkdir(parents=True, exist_ok=True)
    subprocess.run(["tar", "--zstd", "-xf", str(archive), "-C", str(dest)], check=True)
    print(f"OK: restored to {dest}. Verify: python3 pocket.py counts; smoke invoke one route.")

if __name__ == "__main__":
    main()
