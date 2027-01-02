"""A read-only lifecycle view must not consume plans or advance clock."""
import unittest
import route_plan_ledger as ledger
from test_route_plan_ledger import CTX,REQ,SCHEMA,RAW
class LifecycleInspection(unittest.TestCase):
    def setUp(self):self.l=ledger.SyntheticPlanLedger()
    def issue(self,nonce,tick=10,ttl=5):
        return self.l.issue(CTX,dict(REQ,nonce=nonce*32),RAW,SCHEMA,tick=tick,ttl=ttl)
    def test_expiry_view_does_not_expire_or_advance_clock(self):
        p=self.issue("a")
        r=self.l.inspect(tick=15)
        self.assertEqual(r["states"],{"issued_unexpired":0,"issued_past_deadline":1,"consumed":0,"cancelled":0,"expired":0})
        self.assertEqual(self.l.consume(p,CTX,dict(REQ,nonce="a"*32),RAW,SCHEMA,tick=11)["status"],"SYNTHETIC_REVIEW_CONSUMED")
        self.assertEqual(self.l.inspect(tick=12)["states"]["consumed"],1)
        self.assertFalse(r["execution_authorized"])
    def test_terminal_states_and_tombstone_capacity(self):
        p=self.issue("a");q=self.issue("b");z=self.issue("c")
        self.l.cancel(q,tick=11)
        self.l.consume(p,CTX,dict(REQ,nonce="a"*32),RAW,SCHEMA,tick=11)
        self.l.consume(z,CTX,dict(REQ,nonce="c"*32),RAW,SCHEMA,tick=15)
        r=self.l.inspect(tick=15)
        self.assertEqual(r["states"],{"issued_unexpired":0,"issued_past_deadline":0,"consumed":1,"cancelled":1,"expired":1})
        self.assertEqual(r["remaining_nonce_slots"],ledger.MAX_PLANS-3)
        self.assertFalse(r["clock_authenticated"]);self.assertTrue(r["projected_read_only"])
    def test_invalid_clock_and_empty_do_not_return_false_state(self):
        self.assertEqual(self.l.inspect(tick=True)["reason"],"INVALID_CLOCK")
        r=self.l.inspect(tick=3)
        self.assertEqual(r["seen_nonce_count"],0);self.assertEqual(r["remaining_nonce_slots"],ledger.MAX_PLANS)
        self.issue("a",tick=4)
        self.assertEqual(self.l.inspect(tick=3)["reason"],"CLOCK_REGRESSION")
