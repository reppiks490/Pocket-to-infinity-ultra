"""Offline request-level tests of the CLI and independent semantic assertions."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from portable_lattice.evidence_pipeline import pipeline as p

FILE = Path(__file__).with_name("example.json")
COMMAND = [sys.executable, "-m", "portable_lattice.evidence_pipeline.pipeline"]


def invoke(raw):
    return subprocess.run(COMMAND, input=raw, capture_output=True, check=False)


class PipelineTest(unittest.TestCase):
    def test_end_to_end(self):
        raw = FILE.read_bytes()
        cp = invoke(raw)
        self.assertEqual(cp.returncode, 0, cp.stderr)
        rep = json.loads(cp.stdout)
        self.assertEqual(invoke(raw).stdout, cp.stdout)
        self.assertEqual(rep["envelope_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(rep["coverage"], "partial_source_rows")
        self.assertEqual(rep["quarantine"]["before"]["result"]["counts"],
                         {"lines": 4, "accepted": 3, "rejected": 1})
        self.assertEqual(rep["quarantine"]["after"]["result"]["rejected"][0]["reason"], "duplicate_key")
        self.assertEqual(rep["quarantine"]["before"]["result"]["rejected"][0]["reason"], "invalid_json")
        drift = rep["observed"]["schema"]["result"]
        self.assertEqual((drift["rows_before"], drift["rows_after"]), (3, 3))
        self.assertEqual(next(f for f in drift["fields"] if f["field"] == "status")["presence_change"], "introduced")
        delta = rep["observed"]["delta"]["result"]
        self.assertEqual(tuple(delta[k] for k in ("unchanged_rows", "removed_rows", "added_rows")), (2, 1, 1))
        number = next(g for g in delta["groups"] if type(g["key"][0]) is int)
        self.assertEqual(number["status"], "duplicate_delta")
        self.assertEqual(number["changes"], [])
        self.assertEqual(number["before_residual"], [{"row": {"id": 1, "v": 5}, "count": 1}])
        self.assertEqual(number["after_residual"][0]["row"]["v"], 6)
        text = next(g for g in delta["groups"] if type(g["key"][0]) is str)
        self.assertEqual(text["status"], "unique_unchanged")
        rt = rep["historical"]["selection"]["result"]
        self.assertEqual(rt["selected_revision_ids"], ["r1", "r2"])
        self.assertEqual(rt["excluded_revision_ids"]["recorded"], ["future-correction"])
        self.assertEqual(rt["counts"]["excluded_recorded"], 1)
        self.assertEqual(rt["comparison_scope"], "as_of_payloads_to_observed_after")
        hd = rep["historical"]["delta"]["result"]
        self.assertEqual((hd["rows_before"], hd["rows_after"]), (2, 3))
        hn = next(g for g in hd["groups"] if type(g["key"][0]) is int)
        self.assertEqual(hn["before_residual"][0]["row"]["v"], 4)
        self.assertNotIn(b'999', json.dumps(hd).encode())
        for s in [*rep["quarantine"].values(), *rep["observed"].values(),
                  *rep["historical"].values()]:
            encoded = json.dumps(s["result"], sort_keys=True, ensure_ascii=True,
                                 allow_nan=False, separators=(",", ":")).encode()
            self.assertEqual(s["result_sha256"], hashlib.sha256(encoded).hexdigest())

    def test_fails_closed(self):
        base = json.loads(FILE.read_bytes())
        bad = [
            b'{"a":1,"a":2}', b'\xff', b'{"foo":NaN}', b' ' * (p.MAX_BYTES + 1),
            json.dumps(dict(base, unknown="value")).encode(),
            json.dumps(dict(base, key_fields=["missing"])).encode(),
            json.dumps(dict(base, key_fields=["id", "id"])).encode(),
            json.dumps(dict(base, before_jsonl='{"id":null}')).encode(),
            json.dumps(dict(base, before_jsonl='{"id":9007199254740992}')).encode(),
            json.dumps(dict(base, before_jsonl="\ud800")).encode(),
            json.dumps(dict(base, known_at="later")).encode(),
            json.dumps(dict(base, revisions=base["revisions"] * 2)).encode(),
            FILE.read_bytes().replace(b'"revision_id": "r1"', b'"revision_id": "r1","revision_id":"r3"'),
        ]
        for raw in bad:
            with self.subTest(raw=raw[:40]):
                cp = invoke(raw)
                self.assertEqual((cp.returncode, cp.stdout), (2, b""))
                self.assertEqual(json.loads(cp.stderr)["error"]["code"], "INVALID_INPUT")

    def test_empty_coverage_is_not_schema_equality(self):
        rep = p.run(json.dumps(dict(before_jsonl="", after_jsonl="", revisions=[],
                         effective_at="2026-01-01T00:00:00Z", known_at="2026-01-01T00:00:00Z",
                         key_fields=["id"])).encode())
        self.assertEqual(rep["coverage"], "no_rows")
        self.assertFalse(rep["observed"]["schema"]["result"]["comparison_available"])
        self.assertFalse(rep["historical"]["schema"]["result"]["comparison_available"])


if __name__ == "__main__":
    unittest.main()
