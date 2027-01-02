"""Display plan shape only after exact query-bound replay; no execution claim."""
import unittest
import review_binding as m
from test_review_workflow import fixture
class VerifiedSummary(unittest.TestCase):
    def test_matched_plan_distinguished_from_authority(self):
        f=fixture();r=m.capture(**f);s=m.summary(r,**f)
        self.assertIn("Exact review replay: MATCHED",s)
        self.assertIn("Candidate ID (advisory): 1",s)
        self.assertIn("Execution authorization: NO",s)
        self.assertIn("Plan: recomputed plan-only shape",s)
    def test_changed_query_clears_candidate_and_plan(self):
        f=fixture();r=m.capture(**f);f["query"]="fixture.table_summary"
        s=m.summary(r,**f)
        self.assertIn("Exact review replay: REFUSED",s)
        self.assertIn("Candidate ID (advisory): none",s)
        self.assertIn("Plan: none",s)
    def test_matched_refusal_and_forged_shape(self):
        f=fixture();f["context"]["permission"]="unknown";r=m.capture(**f)
        self.assertIn("Plan: none",m.summary(r,**f))
        self.assertIn("Review state: REVIEW",m.summary(r,**f))
        bad=dict(r,result=dict(r["result"],selected_id=999))
        s=m.summary(bad,**f)
        self.assertIn("Candidate ID (advisory): none",s)
        self.assertNotIn("999",s)
