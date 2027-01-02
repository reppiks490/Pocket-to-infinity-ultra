import unittest
import route_plan_ledger as l
from test_route_plan_ledger import CTX,REQ,RAW,SCHEMA
class TerminalClock(unittest.TestCase):
    def test_last_legal_issue_can_expire_at_representable_tick(self):
        ledger=l.SyntheticPlanLedger()
        end=2**53-1
        receipt=ledger.issue(CTX,REQ,RAW,SCHEMA,tick=end-1,ttl=1)
        self.assertEqual(receipt['status'],'PLAN_ISSUED')
        self.assertEqual(ledger.inspect(tick=end)['states']['issued_past_deadline'],1)
        self.assertEqual(ledger.consume(receipt,CTX,REQ,RAW,SCHEMA,tick=end)['reason'],'PLAN_EXPIRED')
    def test_overflow_refusal_does_not_move_clock_or_consume_nonce(self):
        ledger=l.SyntheticPlanLedger()
        end=2**53-1
        refused=ledger.issue(CTX,REQ,RAW,SCHEMA,tick=end-1,ttl=2)
        self.assertEqual(refused['reason'],'INVALID_CLOCK')
        self.assertEqual(ledger.inspect(tick=0)['seen_nonce_count'],0)
        self.assertEqual(ledger.issue(CTX,REQ,RAW,SCHEMA,tick=0,ttl=2)['status'],'PLAN_ISSUED')
    def test_old_boundary_expiration_reachable_and_max_tick_not_issueable(self):
        ledger=l.SyntheticPlanLedger()
        old=2**53-1-l.MAX_TTL
        p=ledger.issue(CTX,REQ,RAW,SCHEMA,tick=old,ttl=l.MAX_TTL)
        self.assertEqual(ledger.cancel(p,tick=2**53-1)['reason'],'PLAN_EXPIRED')
        self.assertEqual(ledger.issue(CTX,dict(REQ,nonce='d'*32),RAW,SCHEMA,tick=2**53-1,ttl=1)['reason'],'INVALID_CLOCK')
