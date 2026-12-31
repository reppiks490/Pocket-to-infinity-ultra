import json
import subprocess
import sys
import unittest
from pathlib import Path
from multiset_delta import InputError, compare, decode, MAX_RECORDS, MAX_FIELDS, MAX_BYTES

CLI = Path(__file__).with_name("multiset_delta.py")

class TestMultisetDelta(unittest.TestCase):
    def report(self, before, after, keys=None):
        return compare(before, after, keys or ["id"])

    def test_unique_key_changed(self):
        r = self.report([{"id": 1, "x": 3, "old": None}], [{"id": 1, "x": 4, "new": None}])
        g = r["groups"][0]
        self.assertEqual(g["status"], "unique_changed")
        self.assertEqual(g["changes"], [
            {"field": "new", "before_present": False, "after_present": True, "after_value": None},
            {"field": "old", "before_present": True, "after_present": False, "before_value": None},
            {"field": "x", "before_present": True, "after_present": True, "before_value": 3, "after_value": 4},
        ])
        self.assertEqual((r["unchanged_rows"], r["removed_rows"], r["added_rows"]), (0, 1, 1))

    def test_duplicate_residuals_never_paired(self):
        b=[{"id":"A","x":1}]*3+[{"id":"A","x":2}]
        a=[{"id":"A","x":1}]+[{"id":"A","x":3}]*2
        g=self.report(b,a)["groups"][0]
        self.assertEqual(g["status"],"duplicate_delta")
        self.assertEqual(g["unchanged_count"],1)
        self.assertEqual(g["before_residual"],[{"row":{"id":"A","x":1},"count":2},{"row":{"id":"A","x":2},"count":1}])
        self.assertEqual(g["after_residual"],[{"row":{"id":"A","x":3},"count":2}])
        self.assertEqual(g["changes"],[])

    def test_duplicate_one_each_residual_still_ambiguous(self):
        g=self.report([{"id":1,"x":"same"},{"id":1,"x":"old"}],
                      [{"id":1,"x":"same"},{"id":1,"x":"new"}])["groups"][0]
        self.assertEqual((g["status"],g["changes"]),("duplicate_delta",[]))

    def test_typed_key_separation(self):
        rows=[{"id":1},{"id":True},{"id":1.0},{"id":"1"}]
        r=self.report(rows,rows)
        self.assertEqual(len(r["groups"]),4)
        self.assertEqual(r["unchanged_rows"],4)
        self.assertEqual({type(g["key"][0]) for g in r["groups"]},{int,bool,float,str})

    def test_signed_zero_and_unicode_not_coerced(self):
        r=self.report([{"id":-0.0},{"id":"é"},{"id":"e\u0301"}],
                      [{"id":0.0},{"id":"é"},{"id":"e\u0301"}])
        self.assertEqual(len(r["groups"]),4)
        self.assertEqual((r["unchanged_rows"],r["added_rows"],r["removed_rows"]),(2,1,1))

    def test_typed_nonkey_value_and_missing_null(self):
        g=self.report([{"id":1,"flag":False}], [{"id":1,"flag":0,"optional":None}])["groups"][0]
        self.assertEqual(g["status"],"unique_changed")
        self.assertIs(g["changes"][0]["before_value"],False)
        self.assertEqual(type(g["changes"][0]["after_value"]),int)
        self.assertFalse(g["changes"][1]["before_present"])
        self.assertIsNone(g["changes"][1]["after_value"])

    def test_composite_key_and_delimiter_safety(self):
        b=[{"x":"a|b","y":"c","v":1},{"x":"a","y":"b|c","v":2}]
        a=[{"x":"a|b","y":"c","v":3},{"x":"a","y":"b|c","v":2}]
        r=self.report(b,a,["x","y"])
        self.assertEqual(len(r["groups"]),2)
        self.assertEqual(r["unique_changed_groups"],1)
        self.assertEqual(r["unchanged_rows"],1)

    def test_added_removed_keys_and_empty(self):
        r=self.report([{"id":"gone"}],[{"id":"new"}])
        self.assertEqual({g["status"] for g in r["groups"]},{"added_key","removed_key"})
        self.assertEqual(self.report([],[])["groups"],[])
        self.assertEqual(self.report([], [{"id":1}])["added_rows"],1)

    def test_identical_duplicates_unchanged(self):
        r=self.report([{"id":1}]*2,[{"id":1}]*2)
        self.assertEqual(r["duplicate_key_groups"],1)
        self.assertEqual(r["groups"][0]["status"],"duplicate_unchanged")
        self.assertEqual(r["unchanged_rows"],2)

    def test_permutation_and_field_order(self):
        b=[{"id":"B","z":0},{"id":"A","v":4},{"id":"A","v":3}]
        a=[{"id":"A","v":3},{"id":"B","z":1}]
        rev=lambda rows:[dict(reversed(list(x.items()))) for x in reversed(rows)]
        self.assertEqual(self.report(b,a),self.report(rev(b),rev(a)))

    def test_count_conservation_exhaustive_small_duplicates(self):
        for b in range(4):
            for c in range(4):
                for d in range(4):
                    rows1=[{"id":1,"v":0}]*b+[{"id":1,"v":1}]*c
                    rows2=[{"id":1,"v":0}]*d+[{"id":1,"v":2}]
                    r=self.report(rows1,rows2)
                    self.assertEqual(r["unchanged_rows"], min(b,d))
                    self.assertEqual(r["unchanged_rows"]+r["removed_rows"],len(rows1))
                    self.assertEqual(r["unchanged_rows"]+r["added_rows"],len(rows2))

    def test_refuses_missing_null_keys_and_bad_key_spec(self):
        for rows in ([{}],[{"id":None}],[{"id":[]}],[1]):
            with self.assertRaises(InputError): self.report(rows,[])
        for keys in ([],["id","id"],[1],"id",["id"]*9):
            with self.assertRaises(InputError): compare([],[],keys)

    def test_refuses_nested_nonfinite_and_malformed(self):
        for row in ({"id":1,"x":[]},{"id":1,"x":{}},{"id":1,"x":float("inf")},{"id":1,"x":2**53},{"id":"\ud800"}):
            with self.assertRaises(InputError): self.report([row],[])
        for raw in (b'{"before":[{"id":1,"id":2}],"after":[],"key_fields":["id"]}',
                    b'{"before":[{"id":NaN}],"after":[],"key_fields":["id"]}',
                    b'{"before":[{"id":1e1000}],"after":[],"key_fields":["id"]}',
                    b'{"before":[],"after":[]}', b'{', b'\xff'):
            with self.assertRaises(InputError): decode(raw)

    def test_bounds(self):
        self.assertEqual(self.report([{"id":1}]*MAX_RECORDS,[])["removed_rows"],MAX_RECORDS)
        with self.assertRaises(InputError): self.report([{"id":1}]*(MAX_RECORDS+1),[])
        with self.assertRaises(InputError): self.report([{"id":1,**{str(i):0 for i in range(MAX_FIELDS)}}],[])
        with self.assertRaises(InputError): self.report([{"id":1,"x":"x"*4097}],[])
        with self.assertRaises(InputError): self.report([{"id":1,"x":"é"*2049}],[])
        with self.assertRaises(InputError): self.report([{"id":1,"x":"x"*4096}]*300,[])
        with self.assertRaises(InputError): decode(b" "*(MAX_BYTES+1))

    def test_actual_cli_and_error(self):
        good=b'{"before":[{"id":1,"x":true}],"after":[{"id":1,"x":1}],"key_fields":["id"]}'
        p=subprocess.run([sys.executable,"-I","-B",str(CLI)],input=good,capture_output=True,timeout=10,check=True)
        self.assertEqual(json.loads(p.stdout),self.report([{"id":1,"x":True}],[{"id":1,"x":1}]))
        self.assertEqual(p.stderr,b"")
        bad=subprocess.run([sys.executable,"-I","-B",str(CLI)],input=b'{"before":[{"private":"SECRET"}],"after":[],"key_fields":["id"]}',capture_output=True,timeout=10)
        self.assertEqual((bad.returncode,bad.stdout),(2,b""))
        self.assertNotIn(b"SECRET",bad.stderr)

if __name__=="__main__":
    unittest.main()
