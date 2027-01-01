"""Build a reproducible Pocket Foundry handoff from one Git commit."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import tarfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
PINS = "portable_unified/source_pins.json"
REQUIRED = {
    "FOUNDRY.md", "Start-Pocket.cmd", "scripts/package_foundry.py",
    "activation.py", "offline_cli.py", "pocket.py", "readiness.py", "skill_audit.py",
    "reports/REPORT-ACTIVATION-WAVE-U2.md", "offline/manifest.json", "offline/host.mjs",
    "portable_unified/unified.py", PINS, "pocket_foundry/cli.py", "pocket_foundry/engine.py",
    "pocket_foundry/web/index.html", "pocket_foundry/web/app.js", "pocket_foundry/web/style.css",
    "tests/test_foundry_runtime.py", "tests/foundry_browser.py",
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def sources(commit):
    pins = json.loads(git("show", f"{commit}:{PINS}"))
    if not pins or any(not re.fullmatch(
            r"(?:offline|portable_[a-z_]+)/(?:[\w-]+/)*(?:[\w.-]+\.(?:py|mjs|json|md)|SHA256SUMS)",
            name) for name in pins):
        raise ValueError("Unexpected gateway source path")
    paths = REQUIRED.union(pins, {
        "offline/*.mjs", "portable_unified/*.py", "portable_unified/*.json",
        "portable_unified/README.md", "portable_unified/SHA256SUMS",
        "pocket_foundry/*.py", "tests/test_foundry*.py",
    })
    raw = git("archive", "--format=tar", commit, "--", *sorted(paths))
    files = {}
    with tarfile.open(fileobj=BytesIO(raw), mode="r:") as archive:
        for entry in archive:
            if entry.isdir():
                continue
            if not entry.isfile() or not re.fullmatch(r"[\w./-]+", entry.name) or ".." in entry.name.split("/"):
                raise ValueError(f"Unexpected archive entry {entry.name}")
            files[entry.name] = archive.extractfile(entry).read()
    if REQUIRED.difference(files):
        raise ValueError("Required Pocket files are missing")
    hashes = {name: sha256(data).hexdigest() for name, data in files.items()}
    if any(hashes.get(name) != expected for name, expected in pins.items()):
        raise ValueError("Gateway source pin mismatch")
    manifest = {"commit": commit, "sha256": hashes}
    files["SOURCE.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("revision")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    commit = git("rev-parse", "--verify", "--end-of-options", args.revision + "^{commit}").decode().strip()
    files = sources(commit)
    args.output.mkdir(parents=True, exist_ok=True)
    path = args.output / f"Pocket-Foundry-{commit[:12]}.zip"
    with ZipFile(path, "w") as archive:
        for name, data in sorted(files.items()):
            info = ZipInfo(name)  # Fixed ZIP epoch across time zones and rebuilds.
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    digest = sha256(path.read_bytes()).hexdigest()
    line = f"{digest}  {path.name}\n"
    path.with_suffix(".zip.sha256").write_bytes(line.encode("ascii"))
    print(line, end="")


if __name__ == "__main__":
    main()
