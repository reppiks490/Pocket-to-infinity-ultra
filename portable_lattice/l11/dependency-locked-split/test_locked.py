"""Independent BFS/component, shortest path, and exact hash bucket oracle."""
from collections import deque
import copy,hashlib,itertools,json,random,subprocess,sys,tempfile,shutil,py_compile
from pathlib import Path
import unittest
import dependency_locked as m

def req(groups,before,after,legacy=None):
    r=dict(records=[dict(record_id="r"+str(i),group_id=g) for i,g in enumerate(groups)],
           salt="synthetic",partitions=[{"partition":"A","weight":1},{"partition":"B","weight":2},{"partition":"C","weight":1}],
           edges_before=[dict(left=a,right=b) for a,b in before],edges_after=[dict(left=a,right=b) for a,b in after])
    if legacy is not None:r["legacy_assignments"]=[dict(**row,partition=p) for row,p in zip(r["records"],legacy)]
    return r
def graph(groups,edges):
    adj={x:set() for x in groups}
    for e in edges:adj[e["left"]].add(e["right"]);adj[e["right"]].add(e["left"])
    return adj
def bfs_components(adj):
    todo=set(adj);out=[]
    while todo:
        seen={min(todo)};frontier=list(seen)
        while frontier:
            x=frontier.pop()
            for y in adj[x]-seen:seen.add(y);frontier.append(y)
        todo-=seen;out.append(tuple(sorted(seen)))
    return sorted(out)
def path_oracle(adj,starts,ends):
    # Independent per-start breadth layers, keep complete paths and lex order.
    best=None
    for s in sorted(starts):
        q=deque([(s,)]);seen={s}
        while q:
            p=q.popleft()
            if p[-1] in ends:
                if best is None or (len(p),p)<(len(best),best):best=p
                break
            for n in sorted(adj[p[-1]]-seen):seen.add(n);q.append(p+(n,))
    return list(best)
def expected_partition(salt,g,partitions):
    h=hashlib.sha256(b"pocket-lattice-l11-group-v1\0"+json.dumps([salt,g],ensure_ascii=False,separators=(",",":")).encode()).digest()
    ordered=sorted(partitions,key=lambda x:x["partition"])
    bucket=int.from_bytes(h,"big")*sum(x["weight"] for x in ordered)//(1<<256)
    for p in ordered:
        if bucket<p["weight"]:return p["partition"]
        bucket-=p["weight"]
def component_id(members):
    return members[0] if len(members)==1 else "component-sha256:"+hashlib.sha256(b"pocket-lattice-l11-lock-component-v1\0"+json.dumps(list(members),ensure_ascii=False,separators=(",",":")).encode()).hexdigest()
class Tests(unittest.TestCase):
    def check(self,q):
        z=m.audit(q);groups={r["group_id"] for r in q["records"]}
        legacy=q.get("legacy_assignments") or [dict(**r,partition=expected_partition(q["salt"],r["group_id"],q["partitions"])) for r in q["records"]]
        observed={g:set() for g in groups}
        for r in legacy:observed[r["group_id"]].add(r["partition"])
        for w in ("before","after"):
            adj=graph(groups,q["edges_"+w]);comps=bfs_components(adj)
            self.assertEqual(sorted(tuple(c["members"]) for c in z[w]["components"]),comps)
            for c in z[w]["components"]:
                members=c["members"];cid=component_id(members)
                self.assertEqual(c["component_id"],cid)
                self.assertEqual(c["partition"],expected_partition(q["salt"],cid,q["partitions"]))
                labels=sorted(set().union(*(observed[g] for g in members)))
                actual=c["legacy_cross_partition_witnesses"]
                self.assertEqual(len(actual),len(labels)*(len(labels)-1)//2)
                for x in actual:
                    a,b=x["partitions"]
                    self.assertEqual(x["group_path"],path_oracle(adj,{g for g in members if a in observed[g]},{g for g in members if b in observed[g]}))
            by_group={g:c["partition"] for c in z[w]["components"] for g in c["members"]}
            self.assertEqual(z[w]["record_assignments"],[dict(**r,partition=by_group[r["group_id"]]) for r in sorted(q["records"],key=lambda r:r["record_id"])])
        bc=bfs_components(graph(groups,q["edges_before"]));ac=bfs_components(graph(groups,q["edges_after"]))
        bmap={g:component_id(c) for c in bc for g in c};amap={g:component_id(c) for c in ac for g in c}
        self.assertEqual({(x["after_component_id"],tuple(x["before_component_ids"])) for x in z["impact"]["merged_after_components"]},
                         {(component_id(c),tuple(sorted({bmap[g] for g in c}))) for c in ac if len({bmap[g] for g in c})>1})
        self.assertEqual({(x["before_component_id"],tuple(x["after_component_ids"])) for x in z["impact"]["split_before_components"]},
                         {(component_id(c),tuple(sorted({amap[g] for g in c}))) for c in bc if len({amap[g] for g in c})>1})
        old={r["record_id"]:r["partition"] for r in z["before"]["record_assignments"]}
        new={r["record_id"]:r["partition"] for r in z["after"]["record_assignments"]}
        self.assertEqual(z["impact"]["changed_record_ids"],sorted(r for r in old if old[r]!=new[r]))
        return z
    def test_transitive_merge_and_witness(self):
        q=req(["a","b","c"],[("a","b")],[("a","b"),("b","c")],["A","C","B"])
        z=self.check(q)
        self.assertEqual(len(z["impact"]["merged_after_components"]),1)
        witness=next(x for x in z["after"]["components"][0]["legacy_cross_partition_witnesses"] if x["partitions"]==["A","B"])
        self.assertEqual(witness["group_path"],["a","b","c"])
        self.assertEqual(witness["edge_count"],2)
    def test_split_and_intragroup(self):
        q=req(["a","a","b","c"],[("a","b"),("b","c")],[("a","b")],["A","B","A","C"])
        z=self.check(q);self.assertEqual(len(z["impact"]["split_before_components"]),1)
        w=next(x for x in z["after"]["components"][0]["legacy_cross_partition_witnesses"] if x["partitions"]==["A","B"])
        self.assertEqual(w["group_path"],["a"]);self.assertEqual(w["edge_count"],0)
    def test_tie_and_permutation(self):
        q=req(["a","b","c","d"],[],[("a","b"),("a","c"),("b","d"),("c","d")],["A","C","C","B"])
        z=self.check(q);w=next(x for x in z["after"]["components"][0]["legacy_cross_partition_witnesses"] if x["partitions"]==["A","B"])
        self.assertEqual(w["group_path"],["a","b","d"])
        p=copy.deepcopy(q);p["records"].reverse();p["partitions"].reverse();p["legacy_assignments"].reverse()
        p["edges_after"]=[dict(left=x["right"],right=x["left"]) for x in reversed(p["edges_after"])]
        self.assertEqual(z,self.check(p))
    def test_empty_and_isolated(self):
        self.check(req([],[],[]))
        q=req(["é","x"],[],[])
        z=self.check(q);self.assertEqual(z["impact"]["changed_record_ids"],[])
        self.assertEqual(z["legacy_origin"],"derived_original_group_manifest")
    def test_generated(self):
        rng=random.Random(21733)
        for n in range(120):
            groups=[str(i) for i in range(rng.randrange(1,10))]
            rows=groups+groups[:rng.randrange(len(groups))]
            edges=list(itertools.combinations(groups,2))
            q=req(rows,[e for e in edges if rng.randrange(4)==0],[e for e in edges if rng.randrange(3)==0],[rng.choice(["A","B","C"]) for _ in rows])
            self.check(q)
    def test_refusals(self):
        q=req(["a","b"],[],[("a","b")],["A","B"])
        for bad in [
            req(["a"],[],[("a","b")]),req(["a"],[],[("a","a")]),req(["a","b"],[],[("a","b"),("b","a")]),
            req(["a","b"],[],[("a","b"),("a","b")]),dict(q,legacy_assignments=None),
            dict(q,legacy_assignments=q["legacy_assignments"][:1]),dict(q,extra=True),
            dict(q,legacy_assignments=[dict(q["legacy_assignments"][0],group_id="fake"),q["legacy_assignments"][1]]),
            dict(q,legacy_assignments=[dict(q["legacy_assignments"][0],partition="unknown"),q["legacy_assignments"][1]]),
            dict(q,records=q["records"]*2),req([str(i) for i in range(257)],[],[]),
            req(["a","b",component_id(["a","b"])],[],[("a","b")]),

        ]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):m.audit(bad)
    def test_boundary_cli(self):
        groups=[str(i) for i in range(256)];q=req(groups,[],[(groups[i],groups[i+1]) for i in range(255)])
        z=m.audit(q);self.assertEqual(len(z["after"]["components"]),1);self.assertEqual(len(z["after"]["components"][0]["members"]),256)
        dense=[str(i) for i in range(65)]
        edges=list(itertools.combinations(dense,2))
        self.assertEqual(m.audit(req(dense,[],edges[:2048]))["after"]["edge_count"],2048)
        with self.assertRaises(ValueError):m.audit(req(dense,[],edges[:2049]))
        self.assertEqual(m.audit(req(["same"]*2000,[],[]))["record_count"],2000)
        with self.assertRaises(ValueError):m.audit(req(["same"]*2001,[],[]))
        cli=Path(__file__).with_name("dependency_locked.py")
        raw=json.dumps(q).encode()
        for data in (raw,raw+b" "*(4194304-len(raw))):
            p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=data,capture_output=True)
            self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),z)
        for data in (b'{"records":[],"records":[]}',b'\xff',b' '*4194305):
            p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=data,capture_output=True)
            self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
    def test_dependency_gate(self):
        here=Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as td:
            dst=Path(td)/"portable_lattice"/"l11";(dst/"dependency-locked-split").mkdir(parents=True)
            cli=dst/"dependency-locked-split"/"dependency_locked.py";shutil.copyfile(here/"dependency_locked.py",cli)
            dep=dst/"group_split.py";original=(here.parent/"group_split.py").read_bytes();dep.write_bytes(original)
            raw=json.dumps(req(["a"],[],[])).encode()
            good=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True);self.assertEqual(good.returncode,0)
            dep.write_bytes(original+b'\nprint("BENIGN_PYC")\n')
            py_compile.compile(str(dep),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
            dep.write_bytes(original);(cli.parent/"group_split.py").write_text('print("BENIGN_SHADOW")\n')
            p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True);self.assertEqual(p.stdout,good.stdout);self.assertEqual(p.returncode,0)
            dep.write_bytes(original+b'\nprint("BENIGN_TAMPER")\n')
            for absent in (False,True):
                if absent:dep.unlink()
                p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True)
                self.assertEqual(p.stdout,b"");self.assertEqual(p.returncode,2);self.assertEqual(json.loads(p.stderr)["error"]["code"],"DEPENDENCY_MISMATCH")
if __name__=="__main__":unittest.main()
