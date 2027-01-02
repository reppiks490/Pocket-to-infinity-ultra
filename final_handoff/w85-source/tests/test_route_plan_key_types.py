"""Reject nonordinary key identity before synthetic plan state transitions."""
import unittest
import route_policy_proof as policy
import route_plan_ledger as ledger
from test_route_plan_ledger import CTX,REQ,SCHEMA,RAW
class ForeignKey(str):pass

def foreign(mapping,key):
    return {ForeignKey(k) if k==key else k:v for k,v in mapping.items()}

class PlanKeyTypes(unittest.TestCase):
    def test_context_and_request_key_types(self):
        for context,request,reason in [(foreign(CTX,"scope"),REQ,"INVALID_CONTEXT"),(CTX,foreign(REQ,"nonce"),"INVALID_REQUEST")]:
            result=policy.build_plan(context,request,RAW,SCHEMA)
            self.assertEqual(result.get("reason"),reason)
            self.assertFalse(result["execution_authorized"])
    def test_plan_receipt_nonordinary_key_does_not_mutate_replay_set(self):
        plan=policy.build_plan(CTX,REQ,RAW,SCHEMA); used=set()
        r=policy.consume_plan(foreign(plan,"status"),CTX,REQ,RAW,SCHEMA,used)
        self.assertEqual(r.get("reason"),"PLAN_MISMATCH")
        self.assertEqual(used,set())
        self.assertEqual(policy.consume_plan(plan,CTX,REQ,RAW,SCHEMA,used)["status"],"SYNTHETIC_READ_SHAPE_ONLY")
    def test_lifecycle_rejects_nonordinary_receipt_key_before_consumption(self):
        l=ledger.SyntheticPlanLedger()
        plan=l.issue(CTX,REQ,RAW,SCHEMA,tick=10,ttl=5)
        r=l.consume(foreign(plan,"status"),CTX,REQ,RAW,SCHEMA,tick=11)
        self.assertEqual(r.get("reason"),"PLAN_MISMATCH")
        self.assertEqual(l.consume(plan,CTX,REQ,RAW,SCHEMA,tick=12)["status"],"SYNTHETIC_REVIEW_CONSUMED")
