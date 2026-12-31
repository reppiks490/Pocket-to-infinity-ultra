import itertools
import json
import subprocess
import sys
import unittest
from pathlib import Path

from survey_flow import InputError, report, decode, MAX_RECORDS, MAX_BYTES
CLI=Path(__file__).with_name("survey_flow.py")


def respondent(id, eligibility="eligible", invited=True, response_status="none", reason=None):
    r={"id":id,"eligibility":eligibility,"invited":invited,"response_status":response_status}
    if reason is not None:
        r["exclusion_reason"]=reason
    return r


class SurveyFlowTests(unittest.TestCase):
    def test_distinct_eligible_and_invited_denominators(self):
        records=[respondent("a",invited=False),respondent("b","eligible",True,"complete"),
                 respondent("c","eligible",True,"partial"),respondent("d","eligible",True,"none"),
                 respondent("e","eligible",True,"excluded","quality_control")]
        f=report(records)["fractions"]
        self.assertEqual(f["eligible_invited"],{"numerator":4,"denominator":5,"ratio":"4/5"})
        self.assertEqual(f["eligible_complete"],{"numerator":1,"denominator":5,"ratio":"1/5"})
        self.assertEqual(f["invited_eligible_complete"],{"numerator":1,"denominator":4,"ratio":"1/4"})
        self.assertEqual(f["eligible_nonexcluded_recorded_response"],{"numerator":2,"denominator":5,"ratio":"2/5"})
        self.assertEqual(f["invited_eligible_nonexcluded_recorded_response"],{"numerator":2,"denominator":4,"ratio":"1/2"})
        self.assertEqual(f["invited_eligible_excluded"],{"numerator":1,"denominator":4,"ratio":"1/4"})

    def test_unknown_and_ineligible_are_retained_separately(self):
        records=[respondent("eligible","eligible",True,"complete"),respondent("unknown","unknown",True,"complete"),
                 respondent("ineligible","ineligible",True,"partial")]
        r=report(records)
        self.assertEqual(r["eligibility_counts"],{"eligible":1,"ineligible":1,"unknown":1})
        self.assertEqual(r["by_eligibility"]["unknown"]["invited_status_counts"]["complete"],1)
        self.assertEqual(r["by_eligibility"]["ineligible"]["invited_status_counts"]["partial"],1)
        self.assertEqual(r["fractions"]["invited_eligible_complete"],{"numerator":1,"denominator":1,"ratio":"1"})

    def test_excluded_reason_counts_by_stratum(self):
        records=[respondent("a","eligible",True,"excluded","withdrawn"),respondent("b","unknown",True,"excluded","withdrawn"),
                 respondent("c","eligible",True,"excluded","quality_control")]
        r=report(records)
        self.assertEqual(r["exclusion_reason_counts"],{"quality_control":1,"withdrawn":2})
        self.assertEqual(r["by_eligibility"]["eligible"]["exclusion_reason_counts"],{"quality_control":1,"withdrawn":1})
        self.assertEqual(r["fractions"]["invited_eligible_nonexcluded_recorded_response"]["numerator"],0)

    def test_zero_denominator_null_and_positive_denominator_zero_ratio(self):
        r=report([])
        self.assertTrue(all(v=={"numerator":0,"denominator":0,"ratio":None} for v in r["fractions"].values()))
        r=report([respondent("a",invited=False)])
        self.assertEqual(r["fractions"]["eligible_complete"],{"numerator":0,"denominator":1,"ratio":"0"})
        self.assertEqual(r["fractions"]["invited_eligible_complete"],{"numerator":0,"denominator":0,"ratio":None})

    def test_unknown_only_does_not_inflate_eligible_rates(self):
        r=report([respondent("u","unknown",True,"partial"),respondent("i","ineligible",True,"complete")])
        self.assertEqual(r["total_invited"],2)
        self.assertEqual(r["response_status_counts"]["complete"],1)
        self.assertTrue(all(v=={"numerator":0,"denominator":0,"ratio":None} for v in r["fractions"].values()))

    def test_none_invited_and_none_not_invited_separate(self):
        g=report([respondent("a",invited=False),respondent("b")])["by_eligibility"]["eligible"]
        self.assertEqual(g["response_status_counts"]["none"],2)
        self.assertEqual(g["invited_status_counts"]["none"],1)
        self.assertEqual(g["not_invited"],1)

    def test_valid_state_table_every_eligibility(self):
        records=[]
        for e,invited,status in itertools.product(("eligible","ineligible","unknown"),(False,True),("none","partial","complete","excluded")):
            row=respondent(f"{e}-{invited}-{status}",e,invited,status,"quality_control" if status=="excluded" else None)
            if not invited and status!="none":
                with self.assertRaises(InputError): report([row])
            else:
                records.append(row)
        r=report(records)
        self.assertEqual(r["total_records"],15)
        self.assertEqual(r["total_invited"],12)
        self.assertEqual(r["total_not_invited"],3)
        self.assertEqual(r["response_status_counts"],{"none":6,"partial":3,"complete":3,"excluded":3})
        self.assertTrue(r["observation_only"])
        for group in r["by_eligibility"].values():
            self.assertEqual(group["records"],group["invited"]+group["not_invited"])
            self.assertEqual(sum(group["response_status_counts"].values()),group["records"])
            self.assertEqual(sum(group["invited_status_counts"].values()),group["invited"])
            self.assertEqual(sum(group["exclusion_reason_counts"].values()),group["response_status_counts"]["excluded"])

    def test_reason_refusals_and_nullable_absent_reason(self):
        for reason in (None,"","   ","raw explanation","UPPER","reason-with-dash",1,"x"*65):
            with self.subTest(reason=reason),self.assertRaises(InputError): report([respondent("a",response_status="excluded",reason=reason)])
        for status in ("none","partial","complete"):
            with self.assertRaises(InputError): report([respondent("a",response_status=status,reason="quality_control")])
        r=respondent("a");r["exclusion_reason"]=None
        self.assertEqual(report([r])["total_records"],1)

    def test_duplicate_literal_id_refusal_but_no_coercion(self):
        with self.assertRaises(InputError): report([respondent("id"),respondent("id","unknown")])
        self.assertEqual(report([respondent("id"),respondent("ID"),respondent("é"),respondent("e\u0301")])["total_records"],4)
        for bad in ("","   ",1,True,"\ud800","é"*65):
            with self.subTest(id=repr(bad)),self.assertRaises(InputError): report([respondent(bad)])

    def test_unknown_enums_bad_bool_and_shape_refuse(self):
        for row in (respondent("a","maybe"),respondent("a",response_status="finished"),respondent("a",invited=1),
                    respondent("a",invited="true"),{"id":"a"},dict(respondent("a"),unexpected=1),[],1):
            with self.subTest(row=repr(row)),self.assertRaises(InputError): report([row])
        with self.assertRaises(InputError): report({"records":[]})

    def test_order_independent_and_no_id_echo(self):
        a=[respondent("PRIVATE_ID","unknown",True,"excluded","withdrawn"),respondent("other",response_status="complete")]
        self.assertEqual(report(a),report(list(reversed(a))))
        self.assertNotIn("PRIVATE_ID",json.dumps(report(a)))

    def test_maximum_records_and_one_over(self):
        rows=[respondent(str(i)) for i in range(MAX_RECORDS)]
        self.assertEqual(report(rows)["total_records"],MAX_RECORDS)
        with self.assertRaises(InputError):report(rows+[respondent("extra")])

    def test_maximum_utf8_id_and_reason(self):
        r=report([respondent("é"*64,response_status="excluded",reason="r"*64)])
        self.assertEqual(r["total_records"],1)

    def test_transport_duplicates_invalid_numbers_and_extra_key(self):
        cases=(b'{"records":[{"id":"a","id":"b"}]}',b'{"records":[],"records":[]}',
               b'{"records":[{"id":NaN}]}',b'{"records":[{"id":1e1000}]}',
               b'{"records":[],"extra":1}',b'{',b'\xff',b' '*(MAX_BYTES+1))
        for raw in cases:
            with self.subTest(prefix=raw[:50]),self.assertRaises(InputError):decode(raw)

    def test_actual_cli_good_and_bad(self):
        data={"records":[respondent("a",response_status="complete"),respondent("b",invited=False)]}
        p=subprocess.run([sys.executable,"-I","-B",str(CLI)],input=json.dumps(data).encode(),capture_output=True,timeout=10,check=True)
        self.assertEqual(json.loads(p.stdout),report(**data));self.assertEqual(p.stderr,b"")
        bad=subprocess.run([sys.executable,"-I","-B",str(CLI)],input=json.dumps({"records":[respondent("PRIVATE",invited=False,response_status="complete")]}).encode(),capture_output=True,timeout=10)
        self.assertEqual((bad.returncode,bad.stdout),(2,b""));self.assertNotIn(b"PRIVATE",bad.stderr)


if __name__=="__main__":
    unittest.main()
