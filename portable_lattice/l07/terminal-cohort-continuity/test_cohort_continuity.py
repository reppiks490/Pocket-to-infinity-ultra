import collections,copy,hashlib,itertools,json,random,struct,subprocess,sys,tempfile,unittest,shutil
from pathlib import Path
P=Path(__file__).resolve().parent;L=P.parent;K=L/"observed-chain-continuity/observed_chain_continuity.py";CLI=P/"cohort_continuity.py"
def cj(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def run(p,q):return subprocess.run([sys.executable,"-I","-B",str(p)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=120)
def get(p,q):
    z=run(p,q);assert z.returncode==0 and not z.stderr,(z.returncode,z.stderr);return z.stdout
def model(before=(0,0,1,1,2,2),after=(1,1,0,0,2,2),terminals=(False,0,"third")):
    def side(values):
        return dict(children=[dict(cid=f"synthetic-child-{i}",fk=i) for i in range(len(values))],bridges=[dict(id=i,bid=f"synthetic-bridge-{i}",target=t) for i,t in enumerate(values)],parents=[dict(pk=i,tid=t) for i,t in enumerate(terminals)])
    return dict(child_keys=["fk"],bridge_keys=["id"],bridge_parent_keys=["target"],parent_keys=["pk"],child_identity_keys=["cid"],bridge_identity_keys=["bid"],terminal_identity_keys=["tid"],before=side(before),after=side(after))
def bind(q):return dict(chain_request=q,chain_stdout_sha256=sha(get(K,q)))
def token(x):return type(x).__name__,struct.pack(">d",x) if type(x) is float else x
def key(r,fields):
    if any(k not in r or r[k] is None for k in fields):return None
    return tuple(token(r[k]) for k in fields)
def terminal_map(q,s):
    a=q[s];out={}
    for c in a["children"]:
        k=key(c,q["child_keys"]);m=[b for b in a["bridges"] if k is not None and key(b,q["bridge_keys"])==k]
        t=None
        if len(m)==1:
            k=key(m[0],q["bridge_parent_keys"]);p=[b for b in a["parents"] if k is not None and key(b,q["parent_keys"])==k]
            if len(p)==1:
                u=key(p[0],q["terminal_identity_keys"])
                if u is not None and sum(key(x,q["terminal_identity_keys"])==u for x in a["parents"])==1:t=u
        out[key(c,q["child_identity_keys"])]=t
    return out
def oracle(q):
    a,b=terminal_map(q,"before"),terminal_map(q,"after");shared=set(a)&set(b);ids=[i for i in shared if a[i] is not None and b[i] is not None]
    counts=collections.Counter()
    for u,v in itertools.combinations(ids,2):
        x,y=a[u]==a[v],b[u]==b[v]
        counts["both_same" if x and y else "before_only_same" if x else "after_only_same" if y else "neither_same"]+=1
    return len(ids),{k:counts[k] for k in ("both_same","before_only_same","after_only_same","neither_same")}
def check(q):
    r=json.loads(get(CLI,bind(q)));n,counts=oracle(q);assert r["comparable_children"]==n and r["pair_counts"]==counts
    return r
class Tests(unittest.TestCase):
    def test_same_k_histogram_different_cohort_turnover(self):
        a=model();b=model(after=(0,1,0,2,1,2))
        x=json.loads(get(K,a));y=json.loads(get(K,b));self.assertEqual(x["shared_joint"],y["shared_joint"])
        ar=check(a);br=check(b)
        self.assertEqual(ar["comparable_fan_in_histogram"],br["comparable_fan_in_histogram"])
        self.assertEqual(ar["comparable_terminal_identity_change"]["changed"],br["comparable_terminal_identity_change"]["changed"])
        self.assertEqual(ar["pair_counts"],dict(both_same=3,before_only_same=0,after_only_same=0,neither_same=12))
        self.assertEqual(br["pair_counts"],dict(both_same=0,before_only_same=3,after_only_same=3,neither_same=9))
        self.assertEqual((ar["split_before_cohort_count"],ar["merged_after_cohort_count"]),(0,0))
        self.assertEqual((br["split_before_cohort_count"],br["merged_after_cohort_count"]),(3,3))
    def test_unavailable_and_roster_separate(self):
        q=model();q["after"]["children"].pop();q["before"]["children"].pop(0)
        q["after"]["bridges"].append(copy.deepcopy(q["after"]["bridges"][2]))
        q["before"]["parents"][1]["tid"]=None
        r=check(q);self.assertEqual(r["roster"]["removed"],1);self.assertEqual(r["roster"]["added"],1)
        self.assertEqual(sum(r["shared_comparability"].values()),r["roster"]["shared"])
        self.assertEqual(r["shared_comparability"]["both_unavailable"],1)
    def test_zero_and_singleton_are_different(self):
        a=check(model((),(),()));self.assertEqual(a["classification"],"empty_comparable_population");self.assertEqual(a["pair_denominator"],0)
        b=check(model((0,),(0,),(False,)));self.assertEqual(b["classification"],"single_comparable_child_no_pairs");self.assertEqual(b["pair_denominator"],0)
        c=check(model((0,1),(0,1),(False,0)));self.assertEqual(c["classification"],"pairwise_defined");self.assertEqual(c["pair_counts"]["neither_same"],1)
    def test_typed_composite_signed_zero(self):
        q=model((0,1,2,3),(1,0,3,2),(False,0,-0.0,0.0))
        q["terminal_identity_keys"]=["tid","kind"]
        for s in ("before","after"):
            for p in q[s]["parents"]:p["kind"]="typed"
        r=check(q);self.assertEqual(r["comparable_children"],4);self.assertEqual(r["comparable_terminal_identity_change"]["changed"],4)
        self.assertEqual(r["pair_counts"]["neither_same"],6)
    def test_seeded_pairs(self):
        rng=random.Random(707)
        for _ in range(8):
            a=[rng.randrange(3) for i in range(6)];b=[rng.randrange(3) for i in range(6)]
            q=model(a,b);check(q)
    def test_256_boundary(self):
        q=model([0]*256,[0]*256,(False,));r=check(q)
        self.assertEqual(r["pair_denominator"],32640);self.assertEqual(r["pair_counts"]["both_same"],32640)
    def test_refusals_and_privacy(self):
        q=model();x=bind(q)
        out=get(CLI,x);self.assertNotIn(b"synthetic-child",out);self.assertNotIn(b"synthetic-bridge",out)
        for z in [dict(x,chain_stdout_sha256="0"*64),dict(x,extra=True)]:
            a=run(CLI,z);self.assertEqual((a.returncode,a.stdout),(2,b""))
        bad=copy.deepcopy(q);bad["before"]["children"].append(bad["before"]["children"][0]);z=dict(x,chain_request=bad);a=run(CLI,z);self.assertEqual((a.returncode,a.stdout),(2,b""))
        for raw in (b'{"chain_request":{},"chain_request":{}}',b'\xff',b' '*1052673):
            a=run(CLI,raw);self.assertEqual((a.returncode,a.stdout),(2,b""))
    def test_three_dependency_gates(self):
        q=bind(model())
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"portable_lattice/l07";root.mkdir(parents=True)
            rels=["observed-chain-continuity/observed_chain_continuity.py","typed-chain/typed_chain.py","foreign_key_audit.py","terminal-cohort-continuity/cohort_continuity.py"]
            for rel in rels:
                p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy(L/rel,p)
            entry=root/rels[-1]
            for rel in rels[:3]:
                p=root/rel;raw=p.read_bytes();p.write_bytes(raw+b"\nprint('UNREVIEWED_MARKER')\n")
                x=run(entry,q);self.assertEqual((x.returncode,x.stdout),(2,b""));self.assertNotIn(b"UNREVIEWED_MARKER",x.stderr);p.write_bytes(raw)
            self.assertEqual(run(entry,q).returncode,0)
if __name__=="__main__":unittest.main()

