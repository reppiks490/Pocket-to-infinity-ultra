"""Trusted synthetic validator fixtures. The runtime never executes generated source."""
import ast
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ultra.local.contracts import Refused
from ultra.local.validator_build import routes


SCHEMA = {
    "part": {"type": "text", "min": 1, "max": 8},
    "units": {"type": "int", "min": 0, "max": 10},
    "active": {"type": "bool"},
    "batch": {"type": "text", "choices": ["A", "B"], "required": False},
    "weight": {"type": "number", "min": 0.5, "max": 2.5},
}
GOOD = dict(part="valve", units=2, active=True, weight=1.25)
RECORDS = [GOOD, dict(GOOD, units=True), dict(GOOD, part="", batch="C"),
           dict(GOOD, active=1), dict(GOOD, weight=0.5, units=10, batch="A"),
           dict(GOOD, extra=1), {}, dict(GOOD, part="×" * 8, units=0, weight=2.5)]


def run_route(name, args):
    op = routes()["dev." + name + "_validator"]
    return op.compute(op.validate(args), None)


def project(schema=SCHEMA, records=RECORDS):
    return run_route("build", {"schema": schema, "records": records})


def review(result, schema=SCHEMA, records=RECORDS):
    return run_route("check", {"schema": schema, "records": records, "expected": result["expected"],
                               "source": result["source"]})


def run_fixed_script(payload=b"", *, self_test=False, status=0):
    # Only the constant schema reviewed above can reach the subprocess.
    with tempfile.TemporaryDirectory() as directory:
        code = Path(directory) / "validator.py"
        code.write_text(project()["source"], encoding="utf8")
        args = [sys.executable, "-I", "-B", str(code)]
        if self_test:
            args.append("--self-test")
        result = subprocess.run(args, input=payload, capture_output=True, timeout=10,
                                cwd=directory, env={"LANG": "C.UTF-8", "HOME": directory,
                                                    "PATH": "/usr/local/bin:/usr/bin:/bin"})
        if result.returncode != status or result.stderr:
            raise AssertionError("The fixed synthetic validator failed its subprocess check.")
        return json.loads(result.stdout)


class RecordBuilder(unittest.TestCase):
    def test_archive_accepts_only_trusted_template(self):
        from ultra.local.validator_build import verified_source, render_source, HEADER, BODY
        from ultra.tasks import run_task
        from ultra.bundle import pack, verify
        files={}
        request={"goal":"Build a Python validator", "execute_authorized":True,
                 "inputs":{"schema":SCHEMA, "records":RECORDS}}
        r=run_task(request,run=True,files=files)
        self.assertEqual(r["status"],"TASK_EXECUTED")
        self.assertEqual(verify(pack(files,r))["status"],"VERIFIED")
        text=files["validator.py"].decode()
        self.assertTrue(verified_source(text))
        self.assertNotIn("valve",text)
        self.assertTrue(verified_source(render_source({"symbol":{"type":"text","choices":["O'Connor", 'a"b', 'å']}})))
        for extra in (text+"print(123)", text.replace("import math","import os"),
                      HEADER + "'{}' + 'extra'" + BODY, HEADER + repr('{"x":1}') + BODY,
                      HEADER + repr('{"bad":{"type":"unavailable"}}') + BODY):
            self.assertFalse(verified_source(extra))
            with self.assertRaises(ValueError):
                pack(dict(files,**{"validator.py":extra.encode()}),r)

    def test_independent_verdicts_and_source_digest(self):
        output = project()
        self.assertEqual(output["expected"], [True, False, False, False, True, False, False, True])
        self.assertEqual(output["accepted"], 3)
        self.assertEqual(output["rejected"], 5)
        self.assertEqual(output["source_sha256"], hashlib.sha256(output["source"].encode()).hexdigest())
        self.assertNotIn("valve", output["source"])
        checked = review(output)
        self.assertTrue(checked["valid"])
        self.assertEqual(checked["checks"][2]["errors"], ["batch:CHOICE", "part:RANGE"])
        self.assertEqual(checked["checks"][3]["errors"], ["active:TYPE"])
        self.assertEqual(checked["checks"][5]["errors"], ["UNKNOWN"])
        self.assertEqual(checked["checks"][6]["errors"],
                         ["active:REQUIRED", "part:REQUIRED", "units:REQUIRED", "weight:REQUIRED"])
        reordered = dict(reversed(list(SCHEMA.items())))
        self.assertEqual(project(reordered, [GOOD])["source"], output["source"])

    def test_fixed_trusted_script_and_generated_self_tests(self):
        output = project()
        self.assertEqual(output["self_tests"], 19)
        self.assertEqual(run_fixed_script(self_test=True), {"passed": 19})
        result = run_fixed_script(json.dumps(RECORDS).encode(), status=1)
        self.assertEqual(result["checks"], review(output)["checks"])
        self.assertEqual(run_fixed_script(json.dumps([GOOD]).encode())["accepted"], 1)
        for data in (b'[{"a":1,"a":2}]', b"[NaN]", b"{}", b"\xff", b"x" * 1048577):
            self.assertIn("error", run_fixed_script(data, status=2))

    def test_differential_matrix_against_fixed_script(self):
        # Every row is synthetic. Vary booleans, numeric endpoints, strings and nulls.
        values = itertools.product([True, False, 1, None], [0, True, -1, 1.0, 10, 11],
                                   [0.5, 2, 2.6, False], ["A", "Z", None])
        rows = [dict(GOOD, active=b, units=n, weight=w, batch=t) for b, n, w, t in values]
        actual = run_fixed_script(json.dumps(rows).encode(), status=1)
        self.assertEqual(len(rows), 288)
        self.assertEqual(actual["accepted"], 8)
        for start in range(0, len(rows), 48):
            batch = rows[start:start + 48]
            result = project(records=batch)
            checked = review(result, records=batch)
            self.assertTrue(checked["valid"])
            for local, remote in zip(checked["checks"], actual["checks"][start:start + 48]):
                self.assertEqual(local["valid"], remote["valid"])
                self.assertEqual(local["errors"], remote["errors"])

    def test_tampered_source_and_claims_are_data_only(self):
        result = project()
        for text in (result["source"] + "\nraise RuntimeError()", result["source"].replace("int", "str"),
                     "missing", ""):
            checked = review(dict(result, source=text))
            self.assertFalse(checked["valid"])
            self.assertEqual(checked["issues"], ["SOURCE_MISMATCH"])
        checked = review(dict(result, expected=[True] * len(RECORDS)))
        self.assertFalse(checked["valid"])
        self.assertEqual(checked["issues"], ["EXAMPLE_MISMATCH"])
        with self.assertRaises(Refused):
            review(dict(result, expected=[1] * len(RECORDS)))

    def test_schema_values_are_only_json_data(self):
        # Structural inspection only. This script is never executed.
        tricky = "\")\nraise Exception('break')\n#\\★"
        schema = {"sample": {"type": "text", "choices": [tricky]}}
        output = project(schema, [{"sample": tricky}])
        parsed = ast.parse(output["source"])
        assignment, = [node for node in parsed.body if isinstance(node, ast.Assign)]
        literal, = assignment.value.args
        self.assertIsInstance(literal, ast.Constant)
        self.assertEqual(json.loads(literal.value), schema)
        self.assertFalse(any(isinstance(node, ast.Raise) for node in parsed.body))
        self.assertTrue(review(output, schema, [{"sample": tricky}])["valid"])

    def test_invalid_schema_and_capacity_limits(self):
        for field in ({"type": "integer"}, {"type": "bool", "min": 0}, {"type": "int", "min": True},
                      {"type": "int", "choices": [1, True]}, {"type": "number", "choices": [1, 1.0]},
                      {"type": "text", "max": 4097}, {"type": "text", "max": 2, "choices": ["long"]},
                      {"type": "int", "required": 0}, {"type": "number", "max": 3, "min": 4},
                      {"type": "text", "regex": "unused"}, {"type": "text", "choices": []}):
            with self.subTest(field=field), self.assertRaises(Refused):
                project({"sample": field})
        for schema in ({}, {"bad-name": {"type": "int"}}, {"password": {"type": "text"}},
                       {f"f{i}": {"type": "bool"} for i in range(25)}):
            with self.assertRaises(Refused):
                project(schema)
        for rows in ([], [GOOD] * 65, ["a"], [{"part": "x" * 30000}]):
            with self.assertRaises(Refused):
                project(records=rows)


if __name__ == "__main__":
    unittest.main()
