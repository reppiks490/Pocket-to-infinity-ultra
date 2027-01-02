import copy,hashlib,json,subprocess,sys,unittest
from unittest.mock import patch
from portable_lattice.l05.e08.pipeline import audit,MAX_INPUT_BYTES

def e(entity,seq,rev,d):return dict(entity_id=entity,sequence=seq,revision_id=rev,payload_sha256=d*64)
def w(entity,start,end):return dict(entity_id=entity,start=start,end=end)
def d(id,digest,kind="external"):return dict(dataset_id=id,sha256=digest*64,kind=kind)
def fixture():
    before=[e("a",1,"a1","a"),e("a",2,"a2","b"),e("b",1,"b1","c")];after=before+[e("a",3,"a3","d"),e("b",2,"b2","c")]
    return dict(before=before,after=after,before_windows=[w("a",1,2),w("b",1,1)],after_windows=[w("a",1,3),w("b",1,2)],
                mapping=[dict(entity_id="a",dataset_id="A"),dict(entity_id="b",dataset_id="B")],
                datasets=[d("A","b"),d("B","c"),d("X","e","generated"),d("Y","f","generated"),d("Z","1")],
                steps=[dict(step_id="s1",inputs=["A","B"],outputs=["X"]),dict(step_id="s2",inputs=["X"],outputs=["Y"])])
class Tests(unittest.TestCase):
    def test_actual_gate_head_change_and_unchanged_extension(self):
        x=fixture();y=copy.deepcopy(x);r=audit(x);self.assertEqual(x,y)
        self.assertEqual(r["changes"],[dict(dataset_id="A",before_sha256="b"*64,after_sha256="d"*64)])
        self.assertEqual(r["heads"][0]["after"]["sequence"],3);self.assertEqual(r["heads"][1]["status"],"unchanged_payload")
        self.assertEqual(r["impact"]["affected_dataset_ids"],["X","Y"])
        self.assertTrue(r["traversal_performed"])
    def test_independent_reachability_witness(self):
        x=fixture();r=audit(x);edges={}
        for s in x["steps"]:
            sn=("step",s["step_id"]);edges[sn]=[("dataset",d) for d in s["outputs"]]
            for d in s["inputs"]:edges.setdefault(("dataset",d),[]).append(sn)
        seen={("dataset","A")};q=list(seen)
        while q:
            for v in edges.get(q.pop(),[]):
                if v not in seen:seen.add(v);q.append(v)
        self.assertEqual(r["impact"]["affected_dataset_ids"],sorted(n[1] for n in seen if n[0]=="dataset" and n[1]!="A"))
        for witness in r["impact"]["per_change"][0]["downstream"]:
            path=[(n["type"],n["id"]) for n in witness["witness_nodes"]]
            self.assertTrue(all(b in edges[a] for a,b in zip(path,path[1:])))
    def test_all_unchanged_no_traversal(self):
        x=fixture();x["after"][3]["payload_sha256"]="b"*64
        with patch("portable_lattice.l05.e08.pipeline.lineage_impact.impact") as m:
            r=audit(x);m.assert_not_called()
        self.assertEqual(r["changes"],[]);self.assertIsNone(r["impact"]);self.assertFalse(r["traversal_performed"])
    def test_duplicate_counts_retained(self):
        x=fixture();x["before"].append(copy.deepcopy(x["before"][0]));x["after"].append(copy.deepcopy(x["after"][-1]))
        r=audit(x);self.assertEqual(r["continuity"]["counts"]["before_receipts"],4)
        self.assertEqual(r["continuity"]["counts"]["after_receipts"],6)
    def test_bad_sequences_gate_before_impact(self):
        mutations=[lambda x:x["after"].pop(0),lambda x:x["after_windows"][0].update(end=4),lambda x:x["after"].append(e("a",2,"conflict","e")),lambda x:x["after"][3].update(revision_id="a1"),lambda x:x["after_windows"][0].update(start=2),lambda x:x["after_windows"][0].update(end=1),lambda x:x["after"].append(e("b",3,"b3","f")),lambda x:x["before"].pop(0)]
        for mutate in mutations:
            x=fixture();mutate(x)
            with patch("portable_lattice.l05.e08.pipeline.lineage_impact.impact") as m:
                with self.assertRaises(ValueError):audit(x)
                m.assert_not_called()
    def test_mapping_graph_gates(self):
        for mutate in [lambda x:x["mapping"].pop(),lambda x:x["mapping"][1].update(dataset_id="A"),lambda x:x["mapping"][0].update(dataset_id="unknown"),lambda x:x["datasets"][0].update(sha256="0"*64),lambda x:x["steps"][0]["inputs"].append("unknown"),lambda x:x["mapping"].append(dict(entity_id="z",dataset_id="Z"))]:
            x=fixture();mutate(x)
            with patch("portable_lattice.l05.e08.pipeline.lineage_impact.impact") as m:
                with self.assertRaises(ValueError):audit(x)
                m.assert_not_called()
    def test_large_head_coordinate(self):
        x=fixture();n=(1<<53)-1
        x["before"]=[e("a",n,"a","a")];x["after"]=list(x["before"]);x["before_windows"]=[w("a",n,n)];x["after_windows"]=[w("a",n,n)];x["mapping"]=[dict(entity_id="a",dataset_id="A")];x["datasets"][0]["sha256"]="a"*64
        r=audit(x);self.assertFalse(r["traversal_performed"]);self.assertEqual(r["heads"][0]["after"]["sequence"],n)
    def test_hashes_and_determinism(self):
        x=fixture();a=audit(x);self.assertEqual(a,audit(x))
        def sha(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()).hexdigest()
        for key in ["continuity","graph","impact"]:self.assertEqual(a["stage_sha256"][key],sha(a[key]))
    def test_bounds(self):
        x=fixture();x["mapping"]*=33
        with self.assertRaises(ValueError):audit(x)
        x=fixture();x["steps"]*=257
        with self.assertRaises(ValueError):audit(x)
    def test_cli(self):
        argv=[sys.executable,"-m","portable_lattice.l05.e08.pipeline"]
        raw=json.dumps(fixture()).encode();a=subprocess.run(argv,input=raw,capture_output=True,check=True);b=subprocess.run(argv,input=raw,capture_output=True,check=True)
        self.assertEqual(a.stdout,b.stdout);self.assertEqual(json.loads(a.stdout),audit(json.loads(raw)))
        for bad in [b'{"x":1,"x":2}',b'\xff',b'{"x":NaN}',b'x'*(MAX_INPUT_BYTES+1)]:
            r=subprocess.run(argv,input=bad,capture_output=True);self.assertEqual(r.returncode,2);self.assertIn("error",json.loads(r.stdout))
if __name__=="__main__":unittest.main()

