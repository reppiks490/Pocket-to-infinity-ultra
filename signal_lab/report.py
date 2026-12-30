"""Turn a lab.report JSON request into a verified, inert document on stdout.

Uses only the reviewed HTML routes in the matching Pocket source tree.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "portable_unified/unified.py": "bee84fb70dfaf82e751da8e8a6f731171f3976acbff55fa47673a1b5fd9049d6",
    "portable_unified/manifest.json": "771be798dc0050dc91f7b11da029cf5cafa36bbdcb679e56f23c3285fbbefbfb",
    "portable_unified/source_pins.json": "1bb3d33e88573903175ce865ba29b650be9ccf346770b303f543d22eddfad26d",
    "portable_html/html_ops.py": "ea1789ebf3988381be6b4e727becfbfa873dedcbae46998570363dbcb2480e06",
    "portable_html/native_html.py": "d94d9ac6f593704ca7c0a3e5f4fc38814708b3fcdc7c0cfeba82473ccc0412f5",
    "portable_html/source_pins.json": "543e7befb236bf07b923b644951cfe251a80faabf0daa03c4656c802dd198de1",
    "portable_html/manifest.json": "bafa367443174516c10dcdbfeef1a575c7070896ca80626550c3b3a27df90860",
}


def check(condition):
    if not condition:
        raise ValueError("Document verification failed")


def verify_pins(root):
    for name, expected in PINS.items():
        path = root / name
        check(path.resolve() == path and sha256(path.read_bytes()).hexdigest() == expected)


def run(argv, data):
    with TemporaryDirectory(prefix="signal-report-") as tmp:
        env = {"PATH": os.defpath, "LANG": "C.UTF-8", "HOME": tmp, "TMPDIR": tmp}
        reply = subprocess.run(argv, input=data, cwd=tmp, env=env, check=True,
                               timeout=20, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    check(len(reply.stdout) < 400_000)
    return json.loads(reply.stdout)


def call(name, args):
    check(name in ("html.report_create", "html.document_metadata", "html.extract_tables"))
    argv = [sys.executable, "-I", "-B", ROOT / "portable_unified/unified.py", "call", name]
    return run(argv, json.dumps(args, allow_nan=False).encode("utf8"))


def confirm(spec, artifact, metadata, parsed):
    page = artifact["html"].encode("utf-8")
    check(artifact["bytes"] == len(page))
    check(sha256(page).hexdigest() == artifact["sha256"] == metadata["source_sha256"] == parsed["source_sha256"])
    check(metadata["title_values"] == [spec["title"]] and metadata["h1_count"] == 1)
    check(metadata["heading_levels"] == [1] + [2] * len(spec["sections"]))
    expected = [s["table"] for s in spec["sections"] if "table" in s]
    check(len(expected) == len(parsed["tables"]))
    for target, found in zip(expected, parsed["tables"]):
        check(target["caption"] == found["caption"])
        check(target["headers"] == found["header"])
        check(target["rows"] == found["rows"])
    return page


def render(raw):
    check(0 < len(raw) <= 4_194_304)
    verify_pins(ROOT)
    node = shutil.which("node")
    check(node is not None)
    spec = run([node, ROOT / "signal_lab/pocket-signal.mjs", "document"], raw)
    artifact = call("html.report_create", spec)
    doc = {"html": artifact["html"]}
    return confirm(spec, artifact, call("html.document_metadata", doc), call("html.extract_tables", doc))


if __name__ == "__main__":
    try:
        check(len(sys.argv) == 1)
        sys.stdout.buffer.write(render(sys.stdin.buffer.read(4_194_305)))
    except (ValueError, OSError, TypeError, KeyError, subprocess.SubprocessError):
        raise SystemExit("No document emitted. Check the request, local runtimes and pinned Pocket revision.") from None
