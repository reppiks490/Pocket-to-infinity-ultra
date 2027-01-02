"""Bounded batch advisory receipt replay with exact singleton parity."""
import copy
import unittest
from unittest.mock import patch
import intent_receipt as r
import intent_retrieval as intent

def rows():
    return [{"id":1,"name":"forecast intervals","aliases":["band"],"description":"synthetic","state":"declared"},
            {"id":2,"name":"coverage calendar","aliases":["calendar"],"description":"synthetic","state":"declared"}]

def item(query,descriptors,k=10,mode=False):
    return {"receipt":r.capture(query,descriptors,k=k,prefix_review=mode),"query":query,"k":k,"prefix_review":mode}

def singleton(x,descriptors):
    return r.verify(x["receipt"],x["query"],descriptors,k=x["k"],prefix_review=x["prefix_review"])

class BatchReplay(unittest.TestCase):
    def test_one_index_for_mixed_modes_and_exact_parity(self):
        d=rows();items=[item("band",d),item("fore int",d,mode=True),item("absent",d),item("calendar",d,k=1)]
        expected=[singleton(x,d) for x in items]
        with patch.object(intent,"prepare",wraps=intent.prepare) as prepare:
            actual=r.verify_many(items,d)
        self.assertEqual(actual,expected)
        self.assertEqual(prepare.call_count,1)
        self.assertTrue(all(x["status"]=="REPLAY_MATCHED" and not x["invocation_authorized"] for x in actual))

    def test_mixed_tampered_stale_invalid_and_good(self):
        d=rows();base=item("band",d)
        stale=copy.deepcopy(d);stale[0]["description"]="stale"
        cases=[base,item("band",stale),dict(base,query="Band"),dict(base,k=1),dict(base,prefix_review=True),dict(base,query=""),dict(base,k=True),dict(base,receipt={})]
        altered=copy.deepcopy(base);altered["receipt"]["result"]["suggested_id"]=True;cases.append(altered)
        self.assertEqual(r.verify_many(cases,d),[singleton(x,d) for x in cases])
        self.assertEqual([v["reason"] for v in r.verify_many(cases,d)],[None,"SNAPSHOT_CHANGED","QUERY_CHANGED","OPTIONS_CHANGED","OPTIONS_CHANGED","INVALID_REPLAY_INPUT","INVALID_REPLAY_INPUT","INVALID_RECEIPT","RESULT_MISMATCH"])

    def test_limits_and_invalid_item_do_not_prepare(self):
        d=rows()
        for invalid in [None,{},[{}]*65]:
            with self.assertRaises(ValueError):r.verify_many(invalid,d)
        with patch.object(intent,"prepare",wraps=intent.prepare) as prepare:
            self.assertEqual(r.verify_many([],d),[])
            refused=r.verify_many([{},None,{"receipt":{},"query":"bad","k":10,"prefix_review":False}],d)
        self.assertEqual(prepare.call_count,0)
        self.assertEqual([v["reason"] for v in refused],["INVALID_BATCH_ITEM","INVALID_BATCH_ITEM","INVALID_RECEIPT"])

    def test_no_cache_across_calls_and_invalid_descriptor_parity(self):
        d=rows();items=[item("band",d),item("fore",d,mode=True)]
        self.assertEqual(r.verify_many(items,d),[singleton(x,d) for x in items])
        d[0]["state"]="blocked"
        self.assertEqual(r.verify_many(items,d),[singleton(x,d) for x in items])
        self.assertTrue(all(x["reason"]=="SNAPSHOT_CHANGED" for x in r.verify_many(items,d)))
        d[0]["state"]="bad"
        self.assertEqual(r.verify_many(items,d),[singleton(x,d) for x in items])

    def test_full_batch_bound_preserves_order(self):
        d=rows();base=item("band",d);bad=dict(base,query="Band")
        items=[base,bad]*32
        self.assertEqual(r.verify_many(items,d),[singleton(x,d) for x in items])
