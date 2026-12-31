"""Synthetic metadata reachability checks, independent of implementation BFS."""
from collections import deque
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

from portable_lattice.l17.impact import lineage_impact as subject
FILE=Path(__file__).with_name("example.json")
def req():return json.loads(FILE.read_bytes())
def dataset(id,kind="external"):return dict(dataset_id=id,kind=kind,sha256="a"*64)
def step(id,ins,outs):return dict(step_id=id,inputs=ins,outputs=outs)
def change(id):return dict(dataset_id=id,before_sha256="a"*64,after_sha256="b"*64)
def cli(value):
    raw=value if isinstance(value,bytes) else json.dumps(value).encode()
    return subprocess.run([sys.executable,"-m","portable_lattice.l17.impact.lineage_impact"],
                          input=raw,capture_output=True,check=False)
class ImpactTests(unittest.TestCase):
    def test_actual_cli_and_typed_witness(self):
        raw=FILE.read_bytes();p=cli(raw)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(p.stdout,cli(raw).stdout)
        r=json.loads(p.stdout)
        self.assertFalse(r["actual_invalidation_verified"])
        self.assertFalse(r["execution_performed"])
        self.assertEqual(r["seed_dataset_ids"],["a","b","middle"])
        self.assertEqual(r["affected_dataset_ids"],["merge","middle","tail"])
        self.assertEqual(r["affected_nonseed_dataset_ids"],["merge","tail"])
        self.assertEqual(r["not_reached_nonseed_dataset_ids"],["unused"])
        self.assertEqual(r["disconnected_dataset_ids"],["unused"])
        a=next(x for x in r["per_change"] if x["seed_dataset_id"]=="a")
        w=next(x for x in a["downstream"] if x["dataset_id"]=="middle")
        self.assertEqual(w["witness_nodes"],[{"type":"dataset","id":"a"},{"type":"step","id":"a"},{"type":"dataset","id":"middle"}])
        self.assertEqual(w["edge_roles"],["input","output"])
        merge=next(x for x in a["downstream"] if x["dataset_id"]=="merge")
        self.assertEqual(merge["distance_edges"],2)
        affected=next(x for x in r["combined_affected"] if x["dataset_id"]=="tail")
        self.assertEqual(affected["changed_ancestor_dataset_ids"],["a","b","middle"])

    def test_tie_and_order(self):
        spec=dict(datasets=[dataset("a"),dataset("b","generated"),dataset("c","generated"),dataset("z","generated")],
                  steps=[step("zstep",["a"],["c"]),step("astep",["a"],["b"]),step("end",["b","c"],["z"])],
                  changes=[change("a")])
        r=subject.impact(**spec)
        w=next(x for x in r["per_change"][0]["downstream"] if x["dataset_id"]=="z")
        self.assertEqual(w["witness_nodes"][1]["id"],"astep")
        self.assertEqual(w["distance_edges"],4)
        for k in ("datasets","steps","changes"):spec[k].reverse()
        for s in spec["steps"]:s["inputs"].reverse();s["outputs"].reverse()
        self.assertEqual(r,subject.impact(**spec))

    def test_weak_related_not_reached(self):
        spec=dict(datasets=[dataset("a"),dataset("b"),dataset("z","generated")],
                  steps=[step("s",["a","b"],["z"])],changes=[change("z")])
        r=subject.impact(**spec)
        self.assertEqual(r["affected_dataset_ids"],[])
        self.assertEqual(r["not_reached_nonseed_dataset_ids"],["a","b"])
        self.assertEqual(r["disconnected_dataset_ids"],[])
        self.assertEqual(r["weakly_related_not_reached_dataset_ids"],["a","b"])

    def test_invalid_graph_and_changes(self):
        specs=[]
        x=req();x["steps"][0]["inputs"].append("missing");specs.append((x,"INVALID_GRAPH"))
        x=req();x["steps"][0]["inputs"].append("tail");specs.append((x,"INVALID_GRAPH"))
        x=req();x["steps"][0]["outputs"].append("a");specs.append((x,"INVALID_GRAPH"))
        x=req();x["steps"][0]["outputs"].append("merge");specs.append((x,"INVALID_GRAPH"))
        x=req();x["steps"]=[s for s in x["steps"] if s["step_id"]!="tail-step"];specs.append((x,"INVALID_GRAPH"))
        for key,value in [("dataset_id","missing"),("before_sha256","b"*64),("after_sha256","a"*64),("after_sha256","A"*64)]:
            x=req();x["changes"][0][key]=value;specs.append((x,"INVALID_INPUT"))
        x=req();x["changes"].append(x["changes"][0]);specs.append((x,"INVALID_INPUT"))
        x=req();x["changes"]=[];specs.append((x,"INVALID_INPUT"))
        x=req();x["changes"]=[change(str(i)) for i in range(subject.MAX_CHANGES+1)];specs.append((x,"INVALID_INPUT"))
        x=req();x["datasets"].append(x["datasets"][0]);specs.append((x,"INVALID_INPUT"))
        x=req();x["steps"].append(x["steps"][0]);specs.append((x,"INVALID_INPUT"))
        for spec,code in specs:
            p=cli(spec);self.assertEqual((p.returncode,p.stdout),(2,b""))
            self.assertEqual(json.loads(p.stderr)["error"]["code"],code)
        for raw in (b'{"datasets":[],"datasets":[]}',b'\xff',b'{"datasets":NaN}',b' '*(subject.MAX_BYTES+1)):
            p=cli(raw);self.assertEqual((p.returncode,p.stdout),(2,b""))

    def test_graph_and_witness_bounds(self):
        n=subject.MAX_NODES_PER_TYPE+1
        p=cli({"datasets":[dataset(str(i)) for i in range(n)],"steps":[],"changes":[change("0")]})
        self.assertEqual((p.returncode,p.stdout),(2,b""))
        n=400
        spec={"datasets":[dataset("0")]+[dataset(str(i),"generated") for i in range(1,n)],
              "steps":[step("s"+str(i),[str(i-1)],[str(i)]) for i in range(1,n)],
              "changes":[change(str(i)) for i in range(subject.MAX_CHANGES)]}
        p=cli(spec)
        self.assertEqual((p.returncode,p.stdout),(2,b""))
        self.assertEqual(json.loads(p.stderr)["error"]["code"],"INVALID_INPUT")

    def test_independent_dag_oracle(self):
        rng=random.Random(1717)
        for _ in range(150):
            n=rng.randrange(2,12)
            ds=[];ss=[];edges={str(i):[] for i in range(n)}
            for j in range(n):
                parents=[str(k) for k in range(j) if rng.randrange(4)==0]
                ds.append(dataset(str(j),"generated" if parents else "external"))
                if parents:
                    ss.append(step("s"+str(j),parents,[str(j)]))
                    for p in parents:edges[p].append(str(j))
            chosen=sorted(rng.sample(list(edges),rng.randrange(1,min(n,4)+1)))
            r=subject.impact(ds,ss,[change(s) for s in chosen])
            union=set()
            for seed in chosen:
                distances={seed:0};queue=deque([seed])
                while queue:
                    u=queue.popleft()
                    for v in edges[u]:
                        if v not in distances:distances[v]=distances[u]+1;queue.append(v)
                expected=set(distances)-{seed};union|=expected
                result=next(x for x in r["per_change"] if x["seed_dataset_id"]==seed)
                self.assertEqual({x["dataset_id"] for x in result["downstream"]},expected)
                for x in result["downstream"]:
                    self.assertEqual(x["distance_edges"],2*distances[x["dataset_id"]])
                    nodes=x["witness_nodes"];self.assertEqual(nodes[0]["id"],seed)
                    self.assertEqual(nodes[-1]["id"],x["dataset_id"])
                    self.assertEqual(len(nodes)-1,x["distance_edges"])
                    for i in range(0,len(nodes)-1,2):
                        prev,s,nextn=nodes[i:i+3]
                        self.assertEqual([prev["type"],s["type"],nextn["type"]],["dataset","step","dataset"])
                        spec=next(j for j in ss if j["step_id"]==s["id"])
                        self.assertIn(prev["id"],spec["inputs"]);self.assertIn(nextn["id"],spec["outputs"])
            self.assertEqual(r["affected_dataset_ids"],sorted(union))

if __name__=="__main__":
    unittest.main()
