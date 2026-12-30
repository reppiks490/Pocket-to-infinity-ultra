"""Preserve the licensed reference inputs for offline Field Atlas rebuilds."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

SOURCE = Path(__file__).resolve().parents[1] / "field_atlas" / "data"
sys.path.insert(0, str(SOURCE))
import convert
import prepare_observatory

HELP = """# Pocket · Field Atlas reference inputs

This is a data and rebuild supplement to the complete Home handoff. Open SOURCES.md for original URLs, credits, attribution terms and changes. Preserve all licenses with the relevant data. HYG and OpenNGC inputs and adapted observatory data have CC BY-SA 4.0 terms. GeoNames data has CC BY 4.0 terms. The input sheets are data. Do not enable macros or run downloaded material. No account or connection is required.

Run in a new directory after verifying this ZIP and reviewing its code. Use Python 3.12 or later with the standard library.

~~~sh
python3 -I -B convert.py . rebuilt
python3 -I -B prepare_observatory.py . rebuilt/observatory.json
~~~

Compare the SHA-256 digest of each of the four generated files against OUTPUTS.json. The maintainer reviews changes before integrating them. This snapshot accompanies T-216 in Pocket-to-infinity-ultra. It adds no execution routes.
"""

def sha(b):
    return hashlib.sha256(b).hexdigest()

def check(v, name):
    if not v:
        raise ValueError("Integrity check failed for " + name)

def output(inputs, references, dest):
    data = {}
    for root, table in [(inputs, convert.PINS), (references, prepare_observatory.PINS)]:
        for key, pin in table.items():
            if key == "jpl-elements.json":
                continue
            p = root / key
            check(p.is_file() and not p.is_symlink() and p.stat().st_size <= 34000000, key)
            raw = p.read_bytes()
            check(sha(raw) == pin, key)
            if key != "jpl-table.html":
                data[key] = raw
    # The optional data kit redistributes only the numbers, without third-party web assets.
    with tempfile.TemporaryDirectory() as tmp:
        rebuilt = Path(tmp) / "check"
        subprocess.run([sys.executable, "-I", "-B", str(SOURCE / "convert.py"),
                        str(inputs), str(rebuilt)], check=True, timeout=60)
        raw = (json.dumps(json.loads((rebuilt / "sky.json").read_bytes())["orbits"], indent=2) + "\n").encode()
        check(sha(raw) == convert.PINS["jpl-elements.json"], "orbital elements")
        data["jpl-elements.json"] = raw
    for name in ["SOURCES.md", "CC-BY-SA-4.0.txt", "convert.py", "prepare_observatory.py"]:
        data[name] = (SOURCE / name).read_bytes()
    data["README.md"] = HELP.encode()
    table = {x.name: sha(x.read_bytes()) for x in sorted((SOURCE / "bundle").glob("*.json"))}
    check(len(table) == 4, "input inventory")
    data["OUTPUTS.json"] = (json.dumps(table, indent=2) + "\n").encode()
    data["SHA256SUMS.txt"] = "".join(sha(data[k]) + "  " + k + "\n" for k in sorted(data)).encode()
    with ZipFile(dest, "x") as z:
        for key, b in sorted(data.items()):
            f = ZipInfo(key, (2026, 12, 30, 0, 0, 0))
            f.create_system = 3
            f.external_attr = 0o100644 << 16
            z.writestr(f, b, compress_type=ZIP_DEFLATED, compresslevel=7)
    with ZipFile(dest) as z, tempfile.TemporaryDirectory() as tmp:
        check(len(z.namelist()) == len(data) and all(z.read(k) == v for k, v in data.items()), "archive")
        z.extractall(tmp)
        for cmd in (["convert.py", ".", "rebuilt"], ["prepare_observatory.py", ".", "rebuilt/observatory.json"]):
            subprocess.run([sys.executable, "-I", "-B", *cmd], cwd=tmp, check=True, timeout=60)
        for k, d in table.items():
            check(sha((Path(tmp) / "rebuilt" / k).read_bytes()) == d, k)
    pin = sha(dest.read_bytes())
    with Path(str(dest) + ".sha256").open("x") as w:
        w.write(pin + "  " + dest.name + "\n")
    print(json.dumps(dict(sha256=pin, bytes=dest.stat().st_size, outputs=table), sort_keys=True))

if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    for k in ("earth", "sky", "dest"):
        args.add_argument(k, type=Path)
    opt = args.parse_args()
    output(opt.earth, opt.sky, opt.dest)
