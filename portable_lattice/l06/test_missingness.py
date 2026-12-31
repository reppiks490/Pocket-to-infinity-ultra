import itertools
import json
import subprocess
import sys
import unittest
from pathlib import Path
from missingness import InputError, report, decode, MAX_ROWS, MAX_COLUMNS, MAX_BYTES

CLI=Path(__file__).with_name("missingness.py")


class MissingTests(unittest.TestCase):
    def test_distinguishes_absence_null_and_observed_falsey(self):
        r=report([{},{"x":None},{"x":0},{"x":False},{"x":""},{"x":0.0},{"x":"NaN"}],["x"])
        self.assertEqual(r["column_counts"],[{"column":"x","denominator":7,"absent":1,"null":1,"observed":5,"unobserved":2}])
        self.assertEqual(r["patterns"],[{"states":["MISSING"],"count":1},{"states":["NULL"],"count":1},{"states":["OBSERVED"],"count":5}])
        self.assertEqual(r["pairs"],[])

    def test_joint_missing_breakdown_and_denominator(self):
        r=report([{},{"a":None},{"b":None},{"a":None,"b":None},{"a":0,"b":None},{"a":False,"b":""}],["a","b"])
        p=r["pairs"][0]
        self.assertEqual((p["denominator"],p["joint_missing"],p["either_missing"],p["exactly_one_missing"],p["both_observed"]),(6,4,5,1,1))
        self.assertEqual(p["joint_missing_breakdown"],{"absent_absent":1,"absent_null":1,"null_absent":1,"null_null":1})
        self.assertEqual(p["states"]["OBSERVED"]["NULL"],1)
        self.assertEqual(p["states"]["OBSERVED"]["OBSERVED"],1)

    def test_all_nine_pair_states_exact(self):
        states=("MISSING","NULL","OBSERVED")
        rows=[]
        for a,b in itertools.product(states,repeat=2):
            row={}
            for k,s in (("a",a),("b",b)):
                if s!="MISSING": row[k]=None if s=="NULL" else ""
            rows.append(row)
        p=report(rows,["a","b"])["pairs"][0]
        self.assertEqual(p["states"],{a:{b:1 for b in states} for a in states})
        self.assertEqual((p["joint_missing"],p["exactly_one_missing"],p["both_observed"]),(4,4,1))

    def test_pattern_multiplicity(self):
        r=report([{"a":None,"b":1},{"a":None,"b":2},{"a":3}],["a","b"])
        self.assertEqual(r["patterns"],[{"states":["NULL","OBSERVED"],"count":2},{"states":["OBSERVED","MISSING"],"count":1}])

    def test_never_seen_column_and_empty_rows(self):
        r=report([{},{"a":0}],["a","missing"])
        self.assertEqual(r["column_counts"][1],{"column":"missing","denominator":2,"absent":2,"null":0,"observed":0,"unobserved":2})
        self.assertEqual(r["pairs"][0]["joint_missing"],1)
        self.assertEqual(r["pairs"][0]["either_missing"],2)
        empty=report([],["a","b"])
        self.assertEqual(empty["patterns"],[])
        self.assertEqual(empty["pairs"][0]["denominator"],0)
        self.assertEqual(empty["pairs"][0]["joint_missing"],0)

    def test_column_order_and_row_permutation(self):
        rows=[{"a":0,"b":None},{"a":None},{"b":1}]
        r=report(rows,["b","a"])
        self.assertEqual(r,report(list(reversed(rows)),["b","a"]))
        self.assertEqual(r["columns"],["b","a"])
        self.assertEqual((r["pairs"][0]["left"],r["pairs"][0]["right"]),("b","a"))
        self.assertEqual(r["pairs"][0]["states"]["NULL"]["OBSERVED"],1)

    def test_all_small_pattern_conservation(self):
        rows=[{},{"a":None},{"a":0,"b":0},{"a":0,"b":None}]
        for take in itertools.product([False,True],repeat=len(rows)):
            chosen=[row for row,t in zip(rows,take) if t]
            n=len(chosen)
            r=report(chosen,["a","b"])
            self.assertEqual(sum(p["count"] for p in r["patterns"]),n)
            for c in r["column_counts"]:
                self.assertEqual(c["absent"]+c["null"]+c["observed"],n)
                self.assertEqual(c["unobserved"],c["absent"]+c["null"])
            p=r["pairs"][0]
            self.assertEqual(sum(sum(x.values()) for x in p["states"].values()),n)
            self.assertEqual(sum(p["joint_missing_breakdown"].values()),p["joint_missing"])
            self.assertEqual(p["joint_missing"]+p["exactly_one_missing"]+p["both_observed"],n)
            self.assertEqual(p["either_missing"],p["joint_missing"]+p["exactly_one_missing"])

    def test_no_names_beyond_explicit_columns_no_values(self):
        r=json.dumps(report([{"x":"PRIVATE_LITERAL","private_field":"SECRET"}],["x"]))
        self.assertNotIn("PRIVATE_LITERAL",r)
        self.assertNotIn("private_field",r)
        self.assertNotIn("SECRET",r)

    def test_reject_bad_column_spec(self):
        for columns in ([],["x","x"],["x"]*(MAX_COLUMNS+1),[None],"x",["é"*65]):
            with self.subTest(columns=repr(columns)),self.assertRaises(InputError): report([],columns)

    def test_reject_malformed_records_even_unselected_fields(self):
        for rows in ([1],{"x":1},[{"ignored":[]},{"x":1}],[{"ignored":{}}],[{"x":float("nan")}],[{"x":float("inf")}],[{"x":2**53}],[{"x":"\ud800"}],[{1:"a"}]):
            with self.subTest(rows=repr(rows)),self.assertRaises(InputError): report(rows,["x"])

    def test_bounds_row_and_column(self):
        self.assertEqual(report([{}]*MAX_ROWS,["x"])["row_count"],MAX_ROWS)
        many=report([{}],[str(i) for i in range(MAX_COLUMNS)])
        self.assertEqual(len(many["pairs"]),MAX_COLUMNS*(MAX_COLUMNS-1)//2)
        with self.assertRaises(InputError): report([{}]*(MAX_ROWS+1),["x"])
        with self.assertRaises(InputError): report([{str(i):None for i in range(129)}],["x"])
        with self.assertRaises(InputError): report([{"x":"a"*4097}],["x"])
        with self.assertRaises(InputError): report([{"x":"a"*4096}]*300,["x"])

    def test_maximum_shape_pair_margins(self):
        columns=[f"c{i}" for i in range(MAX_COLUMNS)]
        rows=[]
        for i in range(MAX_ROWS):
            row={}
            for j,c in enumerate(columns):
                state=(i//3**(j%7)+j)%3
                if state==1: row[c]=None
                if state==2: row[c]=False
            rows.append(row)
        r=report(rows,columns)
        totals={c["column"]:{"MISSING":c["absent"],"NULL":c["null"],"OBSERVED":c["observed"]}
                for c in r["column_counts"]}
        self.assertEqual(len(r["pairs"]),496)
        self.assertEqual(sum(p["count"] for p in r["patterns"]),MAX_ROWS)
        for pair in r["pairs"]:
            for state in ("MISSING","NULL","OBSERVED"):
                self.assertEqual(sum(pair["states"][state].values()),totals[pair["left"]][state])
                self.assertEqual(sum(row[state] for row in pair["states"].values()),totals[pair["right"]][state])

    def test_exact_utf8_bound_and_literal_unicode(self):
        r=report([{"é":0,"e\u0301":None}],["é","e\u0301"])
        self.assertEqual([c["observed"] for c in r["column_counts"]],[1,0])
        report([{"é"*64:"é"*2048}],["é"*64])
        with self.assertRaises(InputError): report([{"x":"é"*2049}],["x"])

    def test_duplicate_nonfinite_and_transport_refusal(self):
        for raw in (b'{"rows":[{"x":1,"x":2}],"columns":["x"]}',
                    b'{"rows":[],"rows":[],"columns":["x"]}',
                    b'{"rows":[{"x":NaN}],"columns":["x"]}',
                    b'{"rows":[{"x":1e1000}],"columns":["x"]}',
                    b'{"rows":[],"columns":["x"],"oops":true}',b'{',b'\xff',b' '* (MAX_BYTES+1)):
            with self.subTest(prefix=raw[:50]),self.assertRaises(InputError): decode(raw)

    def test_actual_cli_success_and_no_partial_output(self):
        data={"rows":[{"x":False},{"x":None},{}],"columns":["x"]}
        p=subprocess.run([sys.executable,"-I","-B",str(CLI)],input=json.dumps(data).encode(),capture_output=True,timeout=10,check=True)
        self.assertEqual(json.loads(p.stdout),report(**data))
        self.assertEqual(p.stderr,b"")
        bad=subprocess.run([sys.executable,"-I","-B",str(CLI)],input=b'{"rows":[{"x":"PRIVATE","z":[]}],"columns":["x"]}',capture_output=True,timeout=10)
        self.assertEqual((bad.returncode,bad.stdout),(2,b""))
        self.assertNotIn(b"PRIVATE",bad.stderr)


if __name__=="__main__":
    unittest.main()
