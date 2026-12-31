import itertools
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from portable_lattice.l12.balanced.balanced_panel import (
    balanced,decode,stable,verify_source_pin,SOURCE_SHA256,MAX_ROSTER,MAX_WAVES,MAX_SELECTED_WAVES,MAX_RECORDS,MAX_INPUT_BYTES)
from portable_lattice.l12.attrition import audit

ROOT=Path(__file__).resolve().parents[3]
O="eligible_observed";M="eligible_missing";I="ineligible";U="unknown"
STATES=(O,M,I,U)

def record(pid,wave,state):
    return {"id":pid,"wave":wave,"eligible":state!=I,"observed":state==O}

def records_from(pid,waves,states):
    return [record(pid,w,s) for w,s in zip(waves,states) if s!=U]

def states_by_id(report):
    return {x["id"]:x for x in report["id_states"]}

class BalancedTests(unittest.TestCase):
    def test_balanced_all_eligible_and_precedence(self):
        waves=["W1","W2","W3"]
        roster=["a","b","c","d","e","never"]
        vectors=[(O,O,O),(O,M,O),(O,M,U),(I,U,M),(U,O,O),(U,U,U)]
        rows=sum([records_from(pid,waves,vec) for pid,vec in zip(roster,vectors)],[])
        r=balanced(roster,waves,waves,rows)
        self.assertEqual(r["cohorts"]["all_eligible_ids"],["a","b"])
        self.assertEqual(r["cohorts"]["balanced_observed_ids"],["a"])
        self.assertEqual(r["cohorts"]["never_reported_ids"],["never"])
        self.assertEqual(r["classification_counts"],{"balanced_observed":1,"known_eligible_missing":1,"unknown_eligibility":3,"ineligible":1})
        ids=states_by_id(r)
        self.assertEqual(ids["d"]["classification"],"ineligible")
        self.assertEqual(ids["d"]["flags"],{"any_ineligible":True,"any_unknown":True,"any_eligible_missing":True})
        self.assertEqual(ids["c"]["classification"],"unknown_eligibility")
        self.assertEqual(r["fractions"]["balanced_of_all_eligible"],{"numerator":1,"denominator":2,"ratio":"1/2"})

    def test_never_reported_vs_reported_outside_selected(self):
        waves=["W1","W2","W3"]
        r=balanced(["outside","never"],waves,["W1","W3"],[record("outside","W2",O)])
        self.assertEqual(r["cohorts"]["never_reported_ids"],["never"])
        self.assertEqual(states_by_id(r)["outside"]["states"],[U,U])
        self.assertFalse(states_by_id(r)["outside"]["never_reported"])
        self.assertTrue(states_by_id(r)["never"]["never_reported"])
        self.assertEqual(r["selected_wave_audits"][0]["l12_reported_counts"][U],1)
        self.assertEqual(r["selected_wave_audits"][0]["never_reported_unknown_addition"],1)
        self.assertEqual(r["selected_wave_audits"][0]["counts"][U],2)

    def test_pair_intersections_and_fixed_denominators(self):
        waves=["A","B","C"]
        roster=["a","b","c","d"]
        rows=sum([records_from(pid,waves,v) for pid,v in zip(roster,[(O,O,M),(M,O,O),(O,U,O),(I,O,O)])],[])
        r=balanced(roster,waves,waves,rows)
        pairs={(p["left_wave"],p["right_wave"]):p for p in r["pairs"]}
        p=pairs["A","B"]
        self.assertEqual(p["observed_both_ids"],["a"])
        self.assertEqual(p["eligible_both_ids"],["a","b"])
        self.assertEqual(p["observed_both_of_eligible_both"],{"numerator":1,"denominator":2,"ratio":"1/2"})
        self.assertEqual(p["observed_both_of_roster"],{"numerator":1,"denominator":4,"ratio":"1/4"})
        self.assertEqual(pairs["B","C"]["observed_both_ids"],["b","d"])

    def test_excluded_witness_nonobserved_waves(self):
        waves=["a","b","c"]
        r=balanced(["x"],waves,waves,records_from("x",waves,[O,M,I]))
        self.assertEqual(r["excluded_witnesses"],[{"id":"x","classification":"ineligible",
           "nonobserved_waves":[{"wave":"b","state":M},{"wave":"c","state":I}]}])

    def test_empty_roster_and_zero_eligible_denominator(self):
        r=balanced([],["w"],["w"],[])
        self.assertEqual(r["id_states"],[])
        self.assertTrue(all(f["ratio"] is None for f in r["fractions"].values()))
        r=balanced(["a"],["w"],["w"],[])
        self.assertEqual(r["fractions"]["balanced_of_roster"],{"numerator":0,"denominator":1,"ratio":"0"})
        self.assertEqual(r["fractions"]["balanced_of_all_eligible"],{"numerator":0,"denominator":0,"ratio":None})
        self.assertIsNone(r["selected_wave_audits"][0]["observed_fraction"]["ratio"])
        self.assertEqual(r["pairs"],[])

    def test_subset_order_not_inferred(self):
        waves=["third","first","second"]
        r=balanced(["a"],waves,["third","second"],[record("a","third",O),record("a","second",O)])
        self.assertEqual(r["selected_waves"],["third","second"])
        self.assertEqual(r["cohorts"]["balanced_observed_ids"],["a"])
        for selected in ([],["second","third"],["third","third"],["unknown"]):
            with self.assertRaises(ValueError):balanced([],waves,selected,[])

    def test_id_literal_identity_and_determinism(self):
        roster=["a","A","é","e\u0301"];waves=["w1","w2"]
        rows=[record(x,"w1",O) for x in roster]
        r=balanced(roster,waves,waves,rows)
        self.assertEqual(r,balanced(list(reversed(roster)),waves,waves,list(reversed(rows))))
        self.assertEqual(len(r["id_states"]),4)

    def test_independent_small_enumeration(self):
        waves=["w1","w2"];roster=["a","b"];cases=0
        for va,vb in itertools.product(itertools.product(STATES,repeat=2),repeat=2):
            vectors={"a":va,"b":vb}
            rows=records_from("a",waves,va)+records_from("b",waves,vb)
            r=balanced(roster,waves,waves,rows)
            known=[x for x,v in vectors.items() if set(v)<={O,M}]
            obs=[x for x,v in vectors.items() if v==(O,O)]
            self.assertEqual(r["cohorts"]["all_eligible_ids"],known)
            self.assertEqual(r["cohorts"]["balanced_observed_ids"],obs)
            self.assertEqual(r["pairs"][0]["eligible_both_ids"],known)
            self.assertEqual(r["pairs"][0]["observed_both_ids"],obs)
            expected={"balanced_observed":0,"known_eligible_missing":0,"unknown_eligibility":0,"ineligible":0}
            for v in vectors.values():
                if I in v:expected["ineligible"]+=1
                elif U in v:expected["unknown_eligibility"]+=1
                elif M in v:expected["known_eligible_missing"]+=1
                else:expected["balanced_observed"]+=1
            self.assertEqual(r["classification_counts"],expected)
            cases+=1
        self.assertEqual(cases,256)

    def test_l12_actual_count_crosscheck_selected_only(self):
        roster=["a","b","never"];waves=["w1","w2","w3"]
        rows=[record("a","w1",O),record("a","w2",M),record("b","w3",I)]
        r=balanced(roster,waves,["w1","w3"],rows)
        original=audit({"waves":waves,"records":rows})
        for observed,expected in zip(r["selected_wave_audits"],[original["waves"][0],original["waves"][2]]):
            self.assertEqual(observed["l12_reported_counts"],expected["counts"])
            self.assertEqual(observed["counts"][U],expected["counts"][U]+1)
            self.assertEqual(observed["eligible_denominator"],expected["eligible_denominator"])

    def test_invalid_record_roster_or_wave_even_unselected(self):
        waves=["w1","w2"];roster=["a"]
        for rows in ([record("b","w2",O)], [record("a","unknown",O)],
                     [record("a","w2",O),record("a","w2",O)],
                     [{"id":"a","wave":"w2","eligible":False,"observed":True}],
                     [{"id":"a","wave":"w2","eligible":1,"observed":False}]):
            with self.subTest(rows=rows),self.assertRaises(ValueError):balanced(roster,waves,["w1"],rows)
        for bad in (["a","a"],[""],[1],["\ud800"]):
            with self.assertRaises(ValueError):balanced(bad,waves,["w1"],[])
        with self.assertRaises(ValueError):balanced(roster,["w","w"],["w"],[])

    def test_bounds_and_maximum_pairs(self):
        waves=[f"w{i}" for i in range(MAX_SELECTED_WAVES)]
        roster=[str(i) for i in range(MAX_ROSTER)]
        r=balanced(roster,waves,waves,[])
        self.assertEqual(len(r["pairs"]),MAX_SELECTED_WAVES*(MAX_SELECTED_WAVES-1)//2)
        self.assertEqual(r["counts"]["roster"],MAX_ROSTER)
        with self.assertRaises(ValueError):balanced(roster+["extra"],waves,waves,[])
        many=[str(i) for i in range(MAX_WAVES+1)]
        with self.assertRaises(ValueError):balanced([],many,[many[0]],[])
        more=waves+["extra"]
        with self.assertRaises(ValueError):balanced([],more,more,[])
        with self.assertRaises(ValueError):balanced(["a"],["w"],["w"],[record("a","w",O)]*(MAX_RECORDS+1))
        with self.assertRaises(ValueError):decode(b" "*(MAX_INPUT_BYTES+1))

    def test_maximum_observed_intersection_shape(self):
        roster=[f"id{i}" for i in range(MAX_ROSTER)]
        waves=[f"w{i}" for i in range(MAX_SELECTED_WAVES)]
        rows=[record(pid,w,O) for pid in roster for w in waves]
        self.assertEqual(len(rows),MAX_RECORDS)
        r=balanced(roster,waves,waves,rows)
        self.assertEqual(r["counts"]["all_observed"],MAX_ROSTER)
        self.assertEqual(len(r["pairs"]),120)
        self.assertTrue(all(p["observed_both_ids"]==sorted(roster) for p in r["pairs"]))
        long_roster=[f"id{i:03d}"+"x"*123 for i in range(MAX_ROSTER)]
        large=[record(pid,w,O) for pid in long_roster for w in waves]
        with self.assertRaisesRegex(ValueError,"canonical input exceeds"):
            balanced(long_roster,waves,waves,large)

    def test_pair_zero_known_eligible_denominator(self):
        r=balanced(["a","b"],["w1","w2"],["w1","w2"],[record("a","w1",O),record("b","w2",I)])
        pair=r["pairs"][0]
        self.assertEqual(pair["observed_both_of_eligible_both"],{"numerator":0,"denominator":0,"ratio":None})
        self.assertEqual(pair["observed_both_of_roster"],{"numerator":0,"denominator":2,"ratio":"0"})

    def test_transport_duplicate_malformed_numbers(self):
        for raw in (b'{"roster":[],"roster":[],"waves":["w"],"selected_waves":["w"],"records":[]}',
                    b'{"roster":[1],"waves":["w"],"selected_waves":["w"],"records":[]}',
                    b'{"roster":[],"waves":["w"],"selected_waves":["w"],"records":[],"extra":true}',
                    b'{',b'\xff'):
            with self.subTest(raw=raw),self.assertRaises(ValueError):decode(raw)

    def test_actual_cli_and_static_refusal(self):
        q={"roster":["a","never"],"waves":["w1","w2"],"selected_waves":["w1","w2"],"records":[record("a","w1",O)]}
        cmd=[sys.executable,"-B","-m","portable_lattice.l12.balanced.balanced_panel"]
        p=subprocess.run(cmd,cwd=ROOT,input=stable(q),capture_output=True,timeout=10,check=True)
        self.assertEqual(p.stdout,stable(balanced(**q))+b"\n");self.assertEqual(p.stderr,b"")
        q["records"].append(record("PRIVATE","w2",O))
        p=subprocess.run(cmd,cwd=ROOT,input=stable(q),capture_output=True,timeout=10)
        self.assertEqual((p.returncode,p.stdout),(2,b""));self.assertNotIn(b"PRIVATE",p.stderr)

    def test_injected_count_mismatch_and_source_pin(self):
        self.assertEqual(verify_source_pin(),SOURCE_SHA256)
        def bad(spec):
            r=audit(spec);r["waves"][0]["counts"][O]+=1;return r
        with patch("portable_lattice.l12.attrition.audit",side_effect=bad):
            with self.assertRaises(RuntimeError):balanced(["a"],["w"],["w"],[record("a","w",O)])

if __name__=="__main__":unittest.main()
