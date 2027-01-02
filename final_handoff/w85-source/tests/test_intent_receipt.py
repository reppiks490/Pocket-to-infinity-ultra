"""Exact local search receipt replay, not execution authority."""
import copy
import hashlib
import unittest
import intent_retrieval as intent
import intent_prefix as prefix
import intent_receipt as r

def descriptors():
    return [{"id":1,"name":"forecast intervals","aliases":["uncertainty","band"],"description":"synthetic statistics","state":"declared"},
            {"id":2,"name":"date coverage","aliases":["calendar"],"description":"synthetic schedule","state":"declared"}]

class IntentReceipt(unittest.TestCase):
    def test_same_bare_ranking_can_mask_changed_snapshot(self):
        a=descriptors();b=copy.deepcopy(a);b[0]["description"]="changed metadata"
        self.assertEqual(intent.prepare(a).rank("forecast intervals"),intent.prepare(b).rank("forecast intervals"))
        receipt=r.capture("forecast intervals",a)
        self.assertEqual(r.verify(receipt,"forecast intervals",b)["reason"],"SNAPSHOT_CHANGED")
        self.assertFalse(r.verify(receipt,"forecast intervals",b)["invocation_authorized"])

    def test_same_id_with_changed_name_or_state_is_not_reusable(self):
        a=descriptors();receipt=r.capture("band",a)
        for key,new in [("name","different"),("state","blocked")]:
            b=copy.deepcopy(a);b[0][key]=new
            with self.subTest(key=key):
                self.assertEqual(r.verify(receipt,"band",b)["reason"],"SNAPSHOT_CHANGED")

    def test_order_permutation_preserves_snapshot(self):
        a=descriptors();b=list(reversed(copy.deepcopy(a)));b[1]["aliases"].reverse()
        receipt=r.capture("band",a)
        self.assertEqual(receipt,r.capture("band",b))
        self.assertEqual(r.verify(receipt,"band",b)["status"],"REPLAY_MATCHED")
        self.assertFalse(receipt["source_authenticity_verified"])

    def test_query_and_options_bound_even_if_ranking_equal(self):
        a=descriptors();receipt=r.capture("band",a,k=10)
        self.assertEqual(receipt["query_sha256"],hashlib.sha256(b"band").hexdigest())
        self.assertNotIn("band",repr(receipt))
        self.assertEqual(r.verify(receipt,"band",a,k=5)["reason"],"OPTIONS_CHANGED")
        self.assertEqual(r.verify(receipt,"Band",a,k=10)["reason"],"QUERY_CHANGED")
        self.assertEqual(r.verify(receipt,"band",a,prefix_review=True)["reason"],"OPTIONS_CHANGED")

    def test_prefix_and_ambiguous_remain_review_only(self):
        a=descriptors();receipt=r.capture("fore int",a,prefix_review=True)
        self.assertEqual(receipt["result"],prefix.prepare_prefix(a).rank("fore int"))
        self.assertEqual(receipt["result"]["status"],"PREFIX_REVIEW")
        self.assertIsNone(receipt["result"]["suggested_id"])
        self.assertFalse(r.verify(receipt,"fore int",a,prefix_review=True)["invocation_authorized"])
        b=a+[dict(a[0],id=3)]
        tie=r.capture("band",b)
        self.assertEqual(tie["result"]["status"],"AMBIGUOUS")
        self.assertIsNone(tie["result"]["suggested_id"])

    def test_tampered_result_and_bool_as_int_refused(self):
        a=descriptors();x=r.capture("band",a)
        for mutate in [lambda y:y["result"].update(suggested_id=2),lambda y:y["result"].update(suggested_id=True),
                       lambda y:y["result"]["candidates"][0].update(score=False),
                       lambda y:y.update(result_sha256="0"*64)]:
            y=copy.deepcopy(x);mutate(y)
            self.assertEqual(r.verify(y,"band",a)["reason"],"RESULT_MISMATCH")
        y=copy.deepcopy(x);y["invocation_authorized"]=True
        self.assertEqual(r.verify(y,"band",a)["reason"],"INVALID_RECEIPT")

    def test_malformed_receipt_and_replay_inputs_refused(self):
        a=descriptors();x=r.capture("band",a)
        for y in [None,{},dict(x,extra=True),dict(x,k=True)]:
            self.assertEqual(r.verify(y,"band",a)["reason"],"INVALID_RECEIPT")
        for q,k,mode in [("",10,False),("band",True,False),("band",10,1)]:
            self.assertEqual(r.verify(x,q,a,k=k,prefix_review=mode)["reason"],"INVALID_REPLAY_INPUT")
            with self.assertRaises(ValueError):r.capture(q,a,k=k,prefix_review=mode)

    def test_display_control_still_abstains(self):
        a=descriptors();a[0]["name"]="forecast\u202e intervals";receipt=r.capture("band",a)
        self.assertEqual(receipt["result"]["status"],"DISPLAY_REVIEW_REQUIRED")
        self.assertIsNone(receipt["result"]["suggested_id"])
        self.assertEqual(r.verify(receipt,"band",a)["status"],"REPLAY_MATCHED")
