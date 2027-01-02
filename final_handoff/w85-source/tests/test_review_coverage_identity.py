"""A unique descriptor cannot launder an ambiguous coverage identity."""
import unittest
from unittest.mock import patch
import review_workflow as w
import coverage_matrix as c
import route_policy_proof as p
from test_review_workflow import fixture,SOURCE
class CoverageIdentity(unittest.TestCase):
    def added(self,name,kind="remote"):
        f=fixture();f["coverage_rows"].append({"id":3,"kind":kind,"name":name,"state":"blocked","receipt_group":None})
        h=c.report(f["coverage_rows"],SOURCE)["source_bound_sha256"]
        f["expected_pins"]["coverage_sha256"]=h
        f["context"]["snapshot_sha256"]=f["request"]["snapshot_sha256"]=h
        return f
    def test_coverage_only_exact_name_conflict_denies_before_policy(self):
        for kind in ("local","remote"):
            with self.subTest(kind=kind),patch.object(p,"build_plan",wraps=p.build_plan) as build:
                r=w.review(**self.added("fixture.table_summary",kind))
                self.assertEqual(r["reason"],"COVERAGE_REVIEW_REQUIRED")
                build.assert_not_called();self.assertIsNone(r["plan"])
    def test_compatibility_equivalent_unlisted_coverage_identity_denies(self):
        with patch.object(p,"build_plan",wraps=p.build_plan) as build:
            r=w.review(**self.added("ｆixture.table_summary"))
            self.assertEqual(r["reason"],"COVERAGE_REVIEW_REQUIRED")
            build.assert_not_called()
    def test_reference_or_distinct_case_does_not_invent_binding_conflict(self):
        for name,kind in (("fixture.table_summary","reference"),("fixture.TABLE_SUMMARY","remote")):
            with self.subTest(name=name,kind=kind):
                r=w.review(**self.added(name,kind))
                self.assertEqual(r["status"],"PLAN_ONLY")
                self.assertFalse(r["execution_authorized"])
