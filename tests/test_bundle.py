"""Exercise genuine renderer output, independent readback, and corrupted packets."""
import base64
import copy
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ultra.bundle import MAX_ZIP, build_files, pack, validate_chart, verify
from ultra.local import dispatch
from ultra.local.contracts import Refused, canonical
from ultra.tasks import run_task


def rebuild(contents, compression=zipfile.ZIP_STORED):
    """Recalculate member CRCs and manifest, as distinct from a bit flip."""
    buf = io.BytesIO()
    manifest = {"format": "pocket-task-v1", "files": {
        name: {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        for name, raw in contents.items()}}
    data = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
    with zipfile.ZipFile(buf, "w") as archive:
        for name, raw in sorted({**contents, "manifest.json": data}.items()):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, raw, compress_type=compression)
    return buf.getvalue()


class BundleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        args = {"title": r"Inbound \ outbound", "labels": ["East", "West"], "values": [1, -1]}
        cls.chart = dispatch("viz.bar_chart", args, True)["result"]
        cls.files = {}
        request = {"goal": "Sum hours", "execute_authorized": True,
                   "inputs": {"csv": "Team,Hrs\nA,2\nB,4\nA,3", "group": "Team", "value": "Hrs"}}
        cls.receipt = run_task(request, run=True, files=cls.files)
        cls.blob = pack(cls.files, cls.receipt)

    def test_reproducibility_crc_and_independent_checksums(self):
        self.assertEqual(self.blob, pack(dict(reversed(self.files.items())), self.receipt))
        verdict = verify(self.blob)
        self.assertEqual(verdict["status"], "VERIFIED")
        self.assertEqual(verdict["sha256"], hashlib.sha256(self.blob).hexdigest())
        with zipfile.ZipFile(io.BytesIO(self.blob)) as archive:
            self.assertIsNone(archive.testzip())
            manifest = json.loads(archive.read("manifest.json"))
            self.assertEqual(set(manifest["files"]), set(self.files) | {"receipt.json"})
            for name, meta in manifest["files"].items():
                raw = archive.read(name)
                self.assertEqual(len(raw), meta["bytes"])
                self.assertEqual(hashlib.sha256(raw).hexdigest(), meta["sha256"])
            self.assertEqual(json.loads(archive.read("receipt.json")), self.receipt)
            self.assertEqual(json.loads(archive.read("report.json"))["title"], "Sum hours")

    def test_all_actual_charts_in_one_report(self):
        charts = {}
        for route, args in json.loads((ROOT / "samples/routes.json").read_bytes()).items():
            if route.startswith("viz."):
                result = dispatch(route, args, True)["result"]
                charts[result["file"]["name"]] = result
        self.assertGreaterEqual(len(charts), 11)
        files = build_files("Charts", [], {}, charts)
        self.assertEqual(files["report.html"].count(b"data:image/svg+xml;base64,"), len(charts))
        for name, result in charts.items():
            self.assertEqual(files[name], base64.b64decode(result["file"]["base64"]))
        with self.assertRaises(Refused):
            pack(files, self.receipt)  # A receipt from another task cannot bind these charts.

    def test_text_and_csv_remain_data(self):
        unsafe = ["=1+1", " +A1", "\t@SUM(A1)", "\uFEFF＝2", "\n-cmd", '="a,b"']
        safe = ["-2.50", "+3", "München", "a,b", '"quoted"', "a\nb"]
        rows = [["Region", "Total"]] + [list(row) for row in zip(unsafe, safe)]
        files = build_files("</title>", ["<script>1</script>", "[bad](bad)"], {"work.csv": rows}, {})
        html = files["report.html"].decode()
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("default-src 'none'", html)
        self.assertNotIn(b"[bad](bad)", files["report.md"])
        table = list(csv.reader(io.StringIO(files["work.csv"].decode(), newline="")))
        self.assertEqual([r[0] for r in table[1:]], ["'" + s for s in unsafe])
        self.assertEqual([r[1] for r in table[1:]], safe)
        with self.assertRaises(Refused):
            pack(files, {})

    def test_rejects_unsafe_chart_markup(self):
        for body in (
            "<script/>", '<rect onload="x"/>', '<image href="file"/>', '<path fill="url(x)"/>',
            '<text style="color:red"/>', "<foreignObject/>", "<!DOCTYPE x>", "<?xml-stylesheet x?>",
            "<g>" * 13 + "</g>" * 13, '<g stroke="ur&#108;(x)"/>', "<g>"
        ):
            with self.subTest(body=body), self.assertRaises(Refused):
                svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1">{body}</svg>'.encode()
                chart = copy.deepcopy(self.chart)
                chart["bytes"] = len(svg)
                chart["file"]["base64"] = base64.b64encode(svg).decode()
                validate_chart(chart)

    def test_bad_chart_contract(self):
        for update in ({"mime": "text/html"}, {"base64": "??"}, {"name": "../plot.svg"},
                       {"sha256": "0" * 64}):
            with self.subTest(update=update), self.assertRaises(Refused):
                validate_chart({**self.chart, "file": {**self.chart["file"], **update}})
        with self.assertRaises(Refused):
            validate_chart({**self.chart, "bytes": 1})

    def test_bad_names_and_rows(self):
        for tables in ({"../bad": [["x"]]}, {"AUX.csv": [["x"]]}, {"q": [["x"]], "Q": [["x"]]},
                       {"wrong": [["x", "y"], ["x"]]}, {"empty": []}, {"q": [["x"]] * 2002},
                       {"never": [[float("nan")]]}, {"wide": [["x"] * 65]}):
            with self.subTest(names=list(tables)), self.assertRaises(Refused):
                build_files("A", [], tables, {})
        with self.assertRaises(Refused):
            pack(self.files, {"password": "example"})

    def assert_invalid_receipt(self, result, files=None):
        files = self.files if files is None else files
        with self.assertRaises(Refused):
            pack(files, result)
        blob = rebuild({**files, "receipt.json": canonical(result)})
        self.assertEqual(verify(blob)["status"], "INVALID")

    def test_task_receipt_reconciles_with_files(self):
        self.assert_invalid_receipt({})
        for key in ("artifacts", "receipts", "steps", "workflow_sha256", "status", "attempted",
                    "issues", "summary", "trading_authorized", "paid_call_authorized", "production_write_authorized"):
            with self.subTest(missing=key):
                self.assert_invalid_receipt({k: v for k, v in self.receipt.items() if k != key})
        for key, value in (("trading_authorized", True), ("paid_call_authorized", 0),
                           ("production_write_authorized", None), ("workflow_sha256", "g" * 64),
                           ("status", "TASK_PARTIAL"), ("summary", "different"), ("attempted", 1),
                           ("issues", ["unreported"]), ("receipts", self.receipt["receipts"][::-1])):
            with self.subTest(field=key):
                self.assert_invalid_receipt({**self.receipt, key: value})
        result = copy.deepcopy(self.receipt)
        result["artifacts"]["totals.csv"]["bytes"] += 1
        self.assert_invalid_receipt(result)

    def test_plan_and_execution_must_agree(self):
        for collection, key, change in (
            ("receipts", "id", "unexpected"), ("receipts", "route", "viz.donut"),
            ("receipts", "status", "FAILED"), ("receipts", "attempted", False),
            ("receipts", "input_sha256", None), ("receipts", "result_sha256", "f" * 63),
            ("steps", "depends_on", []), ("steps", "depends_on", ["chart"]),
            ("steps", "kind", "external"), ("steps", "depends_on", ["unknown"]),
        ):
            with self.subTest(key=key, value=change):
                result = copy.deepcopy(self.receipt)
                result[collection][1][key] = change
                self.assert_invalid_receipt(result)

    def test_partial_failure_and_skipped_dependency(self):
        def interrupted(route, args, run):
            if route == "table.check_totals":
                raise OSError()
            return dispatch(route, args, run)
        request = json.loads((ROOT / "samples/tasks.json").read_bytes())["brief"]
        files = {}
        with patch("ultra.tasks.dispatch", side_effect=interrupted):
            result = run_task(dict(request, execute_authorized=True), run=True, files=files)
        self.assertEqual(result["status"], "TASK_PARTIAL")
        self.assertEqual([r["status"] for r in result["receipts"][-2:]], ["FAILED", "SKIPPED"])
        self.assertEqual(verify(pack(files, result))["status"], "VERIFIED")
        result["receipts"][-1].update(status="FAILED", attempted=True)
        self.assert_invalid_receipt(result, files)

    def test_rejects_malformed_zip_without_extraction(self):
        for bad in (b"", None, b"a" * (MAX_ZIP + 1), self.blob + b"trailer", self.blob[:-3],
                    self.blob.replace(b"Sum hours", b"Bad hours", 1),
                    self.blob.replace(b"receipt.json", b"zzzzzzz.json"),
                    self.blob.replace(b"manifest.json", b"manifest.jsOn")):
            self.assertEqual(verify(bad)["status"], "INVALID")

    def test_recomputed_hashes_cannot_smuggle_active_content(self):
        members = {**self.files, "receipt.json": canonical(self.receipt)}
        self.assertEqual(rebuild(members), self.blob)
        for update in ({"report.html": b"<script/>"}, {"report.md": b"[link](other)"},
                       {"totals.csv": b'"=1+1"\r\n'}, {"chart.svg": b"<svg/>"},
                       {"../q.csv": b'"x"\r\n'}, {"script.py": b""}, {"REPORT.MD": b""},
                       {"receipt.json": b'{"v":1,"v":2}'}, {"receipt.json": b'{"x":NaN}'}):
            with self.subTest(names=list(update)):
                self.assertEqual(verify(rebuild({**members, **update}))["status"], "INVALID")
        compressed = rebuild({**members, "tiny.csv": b"A" * 750000}, zipfile.ZIP_DEFLATED)
        self.assertEqual(verify(compressed)["status"], "INVALID")


if __name__ == "__main__":
    unittest.main()
