import json
import subprocess
import sys
import unittest
from pathlib import Path

from schema_drift import InputError, compare, decode, MAX_RECORDS, MAX_FIELDS, MAX_BYTES, MAX_TEXT_BYTES, MAX_KEY_BYTES

CLI = Path(__file__).with_name("schema_drift.py")


class TestSchemaDrift(unittest.TestCase):
    def by_field(self, before, after):
        return {x["field"]: x for x in compare(before, after)["fields"]}

    def test_types_null_and_absence_are_distinct(self):
        result = self.by_field([{"x": True}, {"x": 1}, {"x": None}, {}, {"x": 1.0}],
                               [{"x": "1"}, {"x": False}, {}])["x"]
        self.assertEqual(result["before"], {"present": 4, "absent": 1, "null": 1,
            "types": {"boolean": 1, "integer": 1, "real": 1}, "required_observed": False})
        self.assertEqual(result["after"], {"present": 2, "absent": 1, "null": 0,
            "types": {"boolean": 1, "string": 1}, "required_observed": False})
        self.assertEqual(result["types_added"], ["string"])
        self.assertEqual(result["types_removed"], ["integer", "real"])
        self.assertEqual(result["absent_rate_change"], "increased")
        self.assertEqual(result["null_rate_change"], "decreased")

    def test_observed_field_introduced_removed(self):
        fields = self.by_field([{"a": "x"}], [{"b": 3}])
        self.assertEqual(fields["a"]["presence_change"], "removed")
        self.assertEqual(fields["b"]["presence_change"], "introduced")
        self.assertEqual(fields["b"]["before"]["absent"], 1)
        self.assertEqual(fields["b"]["after"]["required_observed"], True)

    def test_unequal_sample_sizes_use_exact_rates(self):
        f = self.by_field([{"x": None}, {}], [{"x": None}, {}, {"x": None}, {}])["x"]
        self.assertEqual(f["absent_rate_change"], "unchanged")
        self.assertEqual(f["null_rate_change"], "unchanged")

    def test_empty_snapshot_does_not_infer_drift(self):
        f = self.by_field([], [{"x": 0}])["x"]
        self.assertEqual(f["presence_change"], "uncomparable_empty_snapshot")
        self.assertEqual(f["types_added"], [])
        self.assertEqual(f["absent_rate_change"], "uncomparable_empty_snapshot")
        self.assertIsNone(f["before"]["required_observed"])
        self.assertEqual(compare([], [])["fields"], [])

    def test_field_order_and_record_permutation(self):
        a = [{"b": 0, "a": None}, {"é": False}]
        b = [{"b": "0"}, {"z": None}]
        self.assertEqual(compare(a, b), compare(list(reversed(a)), list(reversed(b))))
        self.assertEqual([f["field"] for f in compare(a, b)["fields"]], sorted(["a", "b", "é", "z"]))

    def test_null_only_vs_absent(self):
        f = self.by_field([{"x": None}], [{}])["x"]
        self.assertEqual(f["before"]["present"], 1)
        self.assertEqual(f["before"]["null"], 1)
        self.assertEqual(f["before"]["types"], {})
        self.assertEqual(f["after"]["absent"], 1)

    def test_no_value_echo(self):
        result = json.dumps(compare([{"x": "never output this literal"}], [{"x": ""}]))
        self.assertNotIn("never output this literal", result)

    def test_refuses_nested_and_non_object_rows(self):
        for value in ([{"x": {"nested": 1}}], [{"x": [1]}], [1], {"x": 1}):
            with self.subTest(value=value), self.assertRaises(InputError):
                compare(value, [])

    def test_refuses_nonfinite_and_duplicate_json(self):
        for raw in (b'{"before":[{"x":1,"x":2}],"after":[]}',
                    b'{"before":[],"before":[],"after":[]}',
                    b'{"before":[{"x":NaN}],"after":[]}',
                    b'{"before":[{"x":1e1000}],"after":[]}',
                    b'{"before":[],"after":[],"extra":true}', b'{'):
            with self.subTest(raw=raw), self.assertRaises(InputError):
                decode(raw)

    def test_nonfinite_and_bad_unicode_direct_api(self):
        for row in ({"x": float("inf")}, {"x": float("nan")}, {"x": "\ud800"}, {"\ud800": 1},
                    {1: "bad"}, {"x": 2**53}, {"x": object()}):
            with self.subTest(row=repr(row)), self.assertRaises(InputError):
                compare([row], [])

    def test_bounds_accept_limit_and_refuse_overage(self):
        compare([{}] * MAX_RECORDS, [])
        compare([{str(i): None for i in range(MAX_FIELDS)}], [])
        compare([{"x" * MAX_KEY_BYTES: "x" * MAX_TEXT_BYTES}], [])
        for before, after in [([{}]*(MAX_RECORDS + 1), []),
                              ([{str(i): 0 for i in range(MAX_FIELDS)}], [{"extra": 0}]),
                              ([{"x" * (MAX_KEY_BYTES+1): 0}], []),
                              ([{"x": "x" * (MAX_TEXT_BYTES+1)}], [])]:
            with self.subTest(length=len(before)), self.assertRaises(InputError):
                compare(before, after)
        with self.assertRaises(InputError):
            decode(b" " * (MAX_BYTES+1))

    def test_actual_cli_success(self):
        good = b'{"before":[{"id":1},{"id":2}],"after":[{"id":"1"},{}]}'
        p = subprocess.run([sys.executable, "-I", "-B", str(CLI)], input=good,
                           capture_output=True, timeout=10, check=True)
        self.assertEqual(json.loads(p.stdout), compare([{"id":1},{"id":2}], [{"id":"1"},{}]))
        self.assertEqual(p.stderr, b"")

    def test_actual_cli_refuses_and_no_partial_output(self):
        p = subprocess.run([sys.executable, "-I", "-B", str(CLI)],
                           input=b'{"before":[{"secret":"private literal","x":[]}],"after":[]}',
                           capture_output=True, timeout=10, check=False)
        self.assertEqual(p.returncode, 2)
        self.assertEqual(p.stdout, b"")
        self.assertNotIn(b"private literal", p.stderr)


if __name__ == "__main__":
    unittest.main()
