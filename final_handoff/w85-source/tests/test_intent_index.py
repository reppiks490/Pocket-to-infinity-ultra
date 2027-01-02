"""Seed-fixed scale/parity and snapshot isolation tests, synthetic descriptors only."""
import pathlib,random,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import intent_retrieval as candidate
import prior_intent_retrieval as prior

def workload():
    rng=random.Random(8137)
    states=("declared","unverified","blocked","quarantined","unknown")
    rows=[]
    for i in range(1000):
        group=rng.randrange(100)
        rows.append({"id":i,"name":f"module.{group}.item{i}",
                     "aliases":[f"action item{i}",f"group {group}"],
                     "description":f"synthetic table zone{group} item{i}",
                     "state":states[i%len(states)]})
    queries=[]
    for i in rng.sample(range(1000),60):
        queries += [rows[i]["name"],f"item{i} action",f"item{i} table"]
    queries += [f"group {i}" for i in range(20)]+["not present","SYNTHETIC TABLE"]
    return rows,queries

def legacy_projection(result):
    # Compare the entire historical contract; additive tied risk is checked
    # independently in test_intent_normal_risk, including hidden top-k rows.
    return {key:value for key,value in result.items() if key!="best_candidate_review"}

class IntentIndex(unittest.TestCase):
    def test_scale_parity_and_no_authority(self):
        rows,queries=workload()
        index=candidate.prepare(rows)
        for q in queries:
            for k in (1,10):
                expected=prior.rank(q,rows,k=k)
                r=index.rank(q,k=k)
                self.assertEqual(legacy_projection(r),expected,q)
                self.assertFalse(r["invocation_authorized"])
    def test_exact_alias_and_normalization_unicode(self):
        rows=[{"id":1,"name":"Café","aliases":["café"],"description":"coffee","state":"declared"},
              {"id":2,"name":"café","aliases":[],"description":"tea","state":"blocked"}]
        index=candidate.prepare(rows)
        for q in ["Café","CAFÉ","café","coffee","tea"]:
            self.assertEqual(legacy_projection(index.rank(q,k=1)),prior.rank(q,rows,k=1))
    def test_shortlist_is_not_a_match_and_direct_rank_preserved(self):
        rows=[{"id":0,"name":"one","aliases":["alpha","beta"],"description":"sample","state":"declared"},
              {"id":1,"name":"alpha.beta","aliases":[],"description":"sample","state":"unverified"}]
        index=candidate.prepare(rows)
        for q in ("alpha beta","alpha","beta","sample","alpha.beta","not found"):
            expected=prior.rank(q,rows,k=1)
            self.assertEqual(legacy_projection(index.rank(q,k=1)),expected)
            self.assertEqual(legacy_projection(candidate.rank(q,rows,k=1)),expected)
        self.assertEqual([r["id"] for r in index.rank("alpha beta")["candidates"]],[1])
    def test_snapshot_immutable_and_order_independent(self):
        rows,_=workload()
        index=candidate.prepare(rows)
        reverse=candidate.prepare(rows[::-1])
        self.assertEqual(index.snapshot_sha256,reverse.snapshot_sha256)
        expected=index.rank("item0 action")
        rows[0]["aliases"].append("changed")
        rows[0]["state"]="blocked"
        self.assertEqual(index.rank("item0 action"),expected)
        self.assertNotEqual(index.snapshot_sha256,candidate.prepare(rows).snapshot_sha256)
    def test_invalid_inputs_not_laundered_by_index(self):
        rows,_=workload()
        for invalid in (rows+[rows[0]], [dict(rows[0],id=True)], [dict(rows[0],name=chr(0xd800))]):
            with self.assertRaises(ValueError):candidate.prepare(invalid)
        index=candidate.prepare(rows)
        for q in ("",chr(0xd800),1):
            with self.assertRaises(ValueError):index.rank(q)
    def test_token_resource_budget(self):
        from unittest.mock import patch
        rows,_=workload()
        with patch.object(candidate,"MAX_INDEX_MEMBERSHIPS",1,create=True):
            with self.assertRaises(ValueError):candidate.prepare(rows[:1])
