"""Independent fixed acceptance tests. Run python -B -m unittest -v test_vertical_profile.py."""
import unittest,copy
from unittest.mock import patch
import vertical_profile as v
class TestVertical(unittest.TestCase):
    def test_fixed_acceptance(self):
        o=v.run();self.assertEqual(o["producer_calls"],{"AQ03_C":4,"AQ02_C":8})
        cases={c["case"]:c for c in o["cases"]}
        gap=cases["gap_closure"]["snapshots"]
        self.assertEqual([s["verified_ordinals"] for s in gap],[[1],[1,2]])
        self.assertEqual(gap[0]["withheld"],[{"ordinal":2,"reason":"quarantined"},{"ordinal":3,"reason":"quarantined"},{"ordinal":4,"reason":"missing"}])
        self.assertEqual(gap[1]["profile"]["sessions"][0]["poc"]["tied_prices"],["1/10","7/20"])
        self.assertEqual(gap[1]["profile"]["sessions"][0]["poc"]["selected_price"],"1/10")
        self.assertIsNone(gap[1]["profile"]["sessions"][0]["complete_side_delta"])
        full=cases["complete_supplied"]["snapshots"][1]
        self.assertTrue(full["all_declared_parts_verified"])
        self.assertEqual(full["profile"]["all_supplied"]["total_volume"],"15")
        self.assertEqual(full["profile"]["out_of_session"]["total_volume"],"7")
        loss=cases["loss_and_extra"]["snapshots"][1]
        self.assertEqual(loss["verified_ordinals"],[2]);self.assertEqual(loss["extra_ordinals"],[99])
        self.assertEqual(loss["profile"]["all_supplied"]["complete_side_delta"],"-3")
        self.assertIsNone(loss["whole_original_session_delta"])
        empty=cases["empty_supplied"]["snapshots"][1]
        self.assertEqual(empty["profile"]["all_supplied"]["total_volume"],"0")
        self.assertIsNone(empty["profile"]["sessions"][0]["poc"]["selected_price"])
        for c in cases.values():
            for s in c["snapshots"]:self.assertFalse(s["whole_original_tape_verified"]);self.assertIsNone(s["whole_original_session_delta"])
    def test_typed_mapping_refuses(self):
        for line in ("x,1,0.10,1,bid","x,1,0.10,-1,buy","x,1e0,0.10,1,buy","x,1,0.10,1,buy,extra"):
            with self.assertRaises(ValueError):v.rows((",".join(v.HEADER)+"\n"+line+"\n").encode())
    def test_duplicate_events_refused_after_valid_part(self):
        p=v.fixture();p[1]=p[1].replace(b"a2,",b"a0,")
        with patch.object(v,"fixture",return_value=p):
            with self.assertRaisesRegex(ValueError,"duplicate event identities"):v.run()
    def test_forged_receipt_refused(self):
        call=v.call
        def forge(name,request):
            r,h=call(name,request)
            if name=="gap_closure.py":
                for f in r["before_preview"]["frames"]:
                    if f["disposition"]=="verified":f["raw_sha256"]="0"*64
            return r,h
        with patch.object(v,"call",side_effect=forge):
            with self.assertRaisesRegex(ValueError,"raw binding"):v.run()
    def test_actual_producer_refusal(self):
        parts=v.fixture();m=v.independent_manifest(parts)
        with self.assertRaises(ValueError):
            v.call("gap_closure.py",{"schema":"AQ03-V3-gap-closure-1","manifest":m,"manifest_sha256":"0"*64,"before":[],"after":[]})
        e={"id":"x","timestamp_us":1,"price":"0.10","volume":"1","side":"buy"}
        with self.assertRaises(ValueError):v.call("profile_evidence.py",{**v.profile_base(),"events":[e,e]})
    def test_zero_volume_and_side(self):
        e={"id":"z","timestamp_us":1,"price":"0.10","volume":"0","side":None}
        req={**v.profile_base(),"events":[e]};r,h=v.call("profile_evidence.py",req)
        v.oracle([e],r,req)
        self.assertIsNone(r["sessions"][0]["poc"]["selected_price"])
        self.assertIsNone(r["sessions"][0]["complete_side_delta"])
if __name__=="__main__":unittest.main(verbosity=2)
