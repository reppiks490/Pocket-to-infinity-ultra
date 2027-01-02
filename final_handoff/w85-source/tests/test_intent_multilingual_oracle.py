"""Metamorphic multilingual discovery: independent expected state and all top-k."""
import random,unittest
import intent_retrieval as m
import intent_prefix as p
import intent_receipt as rec

def row(i,name,aliases=(),state="declared"):
    return {"id":i,"name":name,"aliases":list(aliases),"state":state,"description":"fixture domain"}
class MultilingualOracle(unittest.TestCase):
    def test_randomized_collision_oracle_retains_status_at_every_limit(self):
        groups=[("café","cafe\u0301","CANONICAL_NAME_REVIEW_REQUIRED"),
                ("ﬃle","ffile","COMPATIBILITY_NAME_REVIEW_REQUIRED"),
                ("Ａlpha","Alpha","COMPATIBILITY_NAME_REVIEW_REQUIRED"),
                ("한글","한글","CANONICAL_NAME_REVIEW_REQUIRED")]
        rng=random.Random(192733)
        for a,b,state in groups:
            for n in range(10):
                i,j=rng.sample(range(1000),2)
                rows=[row(i,a),row(j,b)]
                rows += [row(1001+x,f"decoy{x}") for x in range(8)]
                rng.shuffle(rows)
                for q,top in [(a,i),(b,j)]:
                    indexed=m.prepare(rows); prefix=p.prepare_prefix(rows)
                    all_result=m.rank(q,rows,k=100)
                    for k in (1,2,10):
                        for r in (m.rank(q,rows,k=k),indexed.rank(q,k=k),prefix.rank(q,k=k)):
                            self.assertEqual(r["status"],state)
                            self.assertEqual(r["candidates"],all_result["candidates"][:k])
                            self.assertEqual(r["candidates"][0]["id"],top)
                            self.assertIsNone(r["suggested_id"]);self.assertFalse(r["invocation_authorized"])
    def test_alias_claimants_preserved_beyond_limit_after_permutation(self):
        rng=random.Random(872)
        for n in range(30):
            q=f"route{n}"
            rows=[row(4,q),row(3,"other",[q.upper()],"quarantined"),row(2,"third",[q])]
            rng.shuffle(rows)
            for k in (1,2,3):
                r=m.prepare(rows).rank(q,k=k)
                self.assertEqual(r["status"],"ALIAS_NAME_REVIEW_REQUIRED")
                self.assertEqual(r["exact_name_alias_claimant_ids"],3)
                self.assertEqual(r["candidates"][0]["id"],4)
                self.assertIsNone(r["suggested_id"])
    def test_query_bytes_distinct_even_when_rankings_identical(self):
        rows=[row(1,"bundle",["café"])]
        a=rec.capture("café",rows); b=rec.capture("cafe\u0301",rows)
        self.assertEqual(a["result"],b["result"])
        self.assertNotEqual(a["query_sha256"],b["query_sha256"])
        self.assertEqual(rec.verify(a,"cafe\u0301",rows)["reason"],"QUERY_CHANGED")
        self.assertEqual(rec.verify(a,"café",rows)["status"],"REPLAY_MATCHED")
