import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from evidence.lattice.l15.parity_witness import (
    compare_case, fixed_cases, generated_cases, witness, expected_reports, verify_pins, PINS, stable
)
from portable_lattice.l01.schema_drift import compare as l01
from portable_lattice.l15.nested_shape import compare as l15

ROOT=Path(__file__).resolve().parents[3]


class ParityTests(unittest.TestCase):
    def test_pinned_sources(self):
        self.assertEqual(verify_pins(),PINS)

    def test_adversarial_literal_keys_and_scalar_types(self):
        name,b,a=fixed_cases()[0]
        result=compare_case(name,b,a)
        self.assertEqual(result["field_count"],len(set().union(*(r.keys() for r in b+a))))
        report=l15(b,a,"documents")
        self.assertTrue(all(len(x["path"])<=1 for x in report["paths"]))
        self.assertTrue(all("key" in x["path"][0] for x in report["paths"] if x["path"]))
        p=next(x for x in report["paths"] if x["path"]==[{"key":"a.b"}])
        self.assertEqual(p["before"]["types"],{"boolean":1,"integer":1,"real":1,"null":1})

    def test_empty_and_ratio_edges(self):
        for name,b,a in fixed_cases()[1:6]:
            with self.subTest(name=name):
                report=compare_case(name,b,a)
                self.assertTrue(report["parity_verified"])

    def test_maximum_common_domain(self):
        for name,b,a in fixed_cases()[6:]:
            with self.subTest(name=name):self.assertTrue(compare_case(name,b,a)["parity_verified"])

    def test_seeded_analytic_witness(self):
        cases=generated_cases()
        self.assertEqual(len(cases),256)
        results=[compare_case(name,b,a) for name,b,a in cases]
        self.assertTrue(all(r["parity_verified"] for r in results))
        self.assertEqual(len({x["input_sha256"] for x in results}),len(results))

    def test_permutation_independent_and_distinct_input_identity(self):
        name,b,a=fixed_cases()[0]
        first=compare_case(name,b,a);second=compare_case(name,list(reversed(b)),list(reversed(a)))
        self.assertEqual(first["l01_output_sha256"],second["l01_output_sha256"])
        self.assertEqual(first["l15_output_sha256"],second["l15_output_sha256"])
        self.assertNotEqual(first["input_sha256"],second["input_sha256"])

    def test_oracle_detects_discrepancy_in_either_tool(self):
        name,b,a=fixed_cases()[0]
        def altered_l01(*args):
            r=l01(*args);r["fields"][0]["before"]["absent"]+=1;return r
        def altered_l15(*args):
            r=l15(*args);r["paths"][1]["before"]["types"]["null"]=999;return r
        with patch("portable_lattice.l01.schema_drift.compare",side_effect=altered_l01):
            with self.assertRaises(AssertionError):compare_case(name,b,a)
        with patch("portable_lattice.l15.nested_shape.compare",side_effect=altered_l15):
            with self.assertRaises(AssertionError):compare_case(name,b,a)

    def test_actual_component_cli_matches_analytic_results(self):
        fixture=json.loads((ROOT/"evidence/lattice/l15/fixture.json").read_text())
        b,a=fixture["before"],fixture["after"]
        e1,e15=expected_reports(b,a)
        for module,data,expected in (
            ("portable_lattice/l01/schema_drift.py",fixture,e1),
            ("portable_lattice/l15/nested_shape.py",{**fixture,"mode":"documents"},e15)):
            p=subprocess.run([sys.executable,"-I","-B",str(ROOT/module)],input=stable(data),
                             capture_output=True,timeout=15,check=True)
            self.assertEqual(json.loads(p.stdout),expected)
            self.assertEqual(p.stderr,b"")

    def test_witness_cli_deterministic(self):
        p=subprocess.run([sys.executable,"-B","-m","evidence.lattice.l15.parity_witness"],
                         capture_output=True,timeout=30,check=True)
        self.assertEqual(p.stdout,stable(witness())+b"\n")
        self.assertEqual(p.stderr,b"")


if __name__=="__main__":unittest.main()
