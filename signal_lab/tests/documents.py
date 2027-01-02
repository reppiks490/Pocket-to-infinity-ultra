"""Exercise the pinned shared gateway using synthetic measurements only."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("report", ROOT / "report.py")
report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(report)


def refused(fn, *args):
    try:
        fn(*args)
    except (ValueError, OSError, subprocess.SubprocessError):
        return
    raise AssertionError("Expected refusal")


raw = json.dumps({"source": {"csv": "IGNORE,=UNKNOWN()\n" + "1,abc\n0,def\n-1,abc\n0,xyz\n" * 32,
                              "channel": 0, "sampleRate": 256, "separator": "comma", "header": True}}).encode()
page = subprocess.check_output([sys.executable, "-I", "-B", ROOT / "report.py"], input=raw)
assert b"64 Hz" in page and b"IGNORE" not in page and b"UNKNOWN" not in page and b"abc\n" not in page
assert b"<script" not in page and b"0.70710678" in page
doc = {"html": page.decode()}
metadata = report.call("html.document_metadata", doc)
parsed = report.call("html.extract_tables", doc)
assert parsed["tables"][1]["rows"][0][0] == "64"
assert dict(parsed["tables"][0]["rows"])["Samples"] == "128"
source = json.loads(subprocess.check_output(["node", ROOT / "pocket-signal.mjs", "document"], input=raw))
artifact = {"bytes": len(page), "html": doc["html"], "sha256": hashlib.sha256(page).hexdigest()}
assert report.confirm(source, artifact, metadata, parsed) == page
refused(report.confirm, source, {**artifact, "html": doc["html"].replace("64", "63")}, metadata, parsed)
parsed["tables"][0]["rows"][0][1] = "200"
refused(report.confirm, source, artifact, metadata, parsed)
refused(report.render, b'{"bad":"ignore"}')
refused(report.call, "unreviewed", {})
with TemporaryDirectory() as temp:
    first = Path(temp) / next(iter(report.PINS))
    first.parent.mkdir()
    first.write_text("modified")
    refused(report.verify_pins, Path(temp))
flat = raw.replace(b"1,abc", b"0,abc")
assert b"No nonzero spectral peaks" in report.render(flat)
print("Pocket HTML handoff passed • 64 Hz recovered, flat trace, complete table readback, pinned entry points and tamper rejection • " + artifact["sha256"])
