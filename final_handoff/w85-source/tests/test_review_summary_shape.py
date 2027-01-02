"""Advisory UI cannot relabel contradictory supplied receipt as checked."""
import copy,unittest
from test_review_workflow import fixture
import review_workflow as w

class SummaryShape(unittest.TestCase):
    def test_contradictory_outer_fields_never_show_plan(self):
        r=w.review(**fixture())
        for key,value in (("selected_id",True),("selected_id",None),("reason","MODE_DENIED"),("discovery_status","AMBIGUOUS"),("coverage_status","EMPTY"),("source_commit_claim","bad"),("independent_execution_verified",True)):
            with self.subTest(key=key,value=value):
                self.assertIn("Plan: none",w.summary(dict(r,**{key:value})))
    def test_malformed_inner_fields_never_show_plan(self):
        r=w.review(**fixture())
        for key,value in (("mode","execute"),("scope","live"),("epoch",True),("mock_result_count",1),("reason","MODE_DENIED"),("source_sha256","bad"),("wire_sha256","bad"),("schema_sha256","bad"),("route_sha256","bad")):
            with self.subTest(key=key):
                v=copy.deepcopy(r);v["plan"][key]=value
                self.assertIn("Plan: none",w.summary(v))
        v=copy.deepcopy(r);del v["plan"]["mode"];self.assertIn("Plan: none",w.summary(v))
    def test_positive_shape_never_implies_independent_replay(self):
        r=w.review(**fixture());self.assertIn("Plan: supplied plan-only shape; replay unverified",w.summary(r))
        self.assertIn("Execution authorization: NO",w.summary(r))
if __name__=="__main__":unittest.main()
