import collections,copy,hashlib,itertools,json,random,struct,subprocess,sys,tempfile,unittest,shutil
from pathlib import Path
P=Path(__file__).resolve().parent;L=P.parent;K=L/"observed-chain-continuity/observed_chain_continuity.py";LC=L/"terminal-cohort-continuity/cohort_continuity.py";CLI=P/"scope_continuity.py"
def cj(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def run(p,q):return subprocess.run([sys.executable,"-I","-B",str(p)],input=q if isinstance(q,bytes) else cj(q),capture_output=True,timeout=180)
def get(p,q):
    z=run(p,q);assert z.returncode==0 and not z.stderr,(z.returncode,z.stderr);return z.stdout
def model(before=(0,1,2,3),after=(1,0,2,3),terminals=(False,0,-0.0,0.0)):
    def side(values):
        return dict(children=[dict(cid=f"synthetic-child-{i}",fk=i) for i in range(len(values))],bridges=[dict(id=i,bid=f"synthetic-bridge-{i}",target=t) for i,t in enumerate(values)],parents=[dict(pk=i,tid=t) for i,t in enumerate(terminals)])
    return dict(child_keys=["fk"],bridge_keys=["id"],bridge_parent_keys=["target"],parent_keys=["pk"],child_identity_keys=["cid"],bridge_identity_keys=["bid"],terminal_identity_keys=["tid"],before=side(before),after=side(after))
def bind(q,bs=None,ts=None):
    x=dict(chain_request=q,chain_stdout_sha256=sha(get(K,q)))
    return dict(cohort_request=x,cohort_stdout_sha256=sha(get(LC,x)),bridge_scope=[["synthetic-bridge-0"]] if bs is None else bs,terminal_scope=[[False]] if ts is None else ts)
def tok(x):return type(x).__name__,struct.pack(">d",x) if type(x) is float else x
def key(r,fields):
    if any(k not in r or r[k] is None for k in fields):return None
    return tuple(tok(r[k]) for k in fields)
def identity(row,keys,rows):
    if row is None:return None
    k=key(row,keys);return k if k is not None and sum(key(x,keys)==k for x in rows)==1 else None
def oracle(q):
    req=q["cohort_request"]["chain_request"];bs={tuple(tok(x) for x in t) for t in q["bridge_scope"]};ts={tuple(tok(x) for x in t) for t in q["terminal_scope"]};results=[]
    for side in ("before","after"):
        s=req[side];out={}
        for c in s["children"]:
            k=key(c,req["child_keys"]);matches=[b for b in s["bridges"] if k is not None and key(b,req["bridge_keys"])==k]
            b=matches[0] if len(matches)==1 else None
            p=None
            if b is not None:
                k=key(b,req["bridge_parent_keys"]);matches=[r for r in s["parents"] if k is not None and key(r,req["parent_keys"])==k]
                p=matches[0] if len(matches)==1 else None
            bi=identity(b,req["bridge_identity_keys"],s["bridges"]);ti=identity(p,req["terminal_identity_keys"],s["parents"])
            out[key(c,req["child_identity_keys"])]=("unavailable" if bi is None else "in" if bi in bs else "out","unavailable" if ti is None else "in" if ti in ts else "out")
        results.append(out)
    a,b=results;shared=set(a)&set(b);return collections.Counter(a[i]+b[i] for i in shared),len(shared)
def check(q):
    r=json.loads(get(CLI,q));h,n=oracle(q)
    assert {tuple(x["states"]):x["count"] for x in r["shared_scope_patterns"]}==h and r["roster"]["shared"]==n
    return r
class Tests(unittest.TestCase):
    def test_equal_global_receipt_loses_nominated_scope(self):
        a=model();b=model(after=(0,1,3,2))
        ka=json.loads(get(K,a));kb=json.loads(get(K,b));self.assertEqual(ka["shared_joint"],kb["shared_joint"])
        qa,qb=bind(a),bind(b)
        la=json.loads(get(LC,qa["cohort_request"]));lb=json.loads(get(LC,qb["cohort_request"]))
        for k in ("pair_counts","comparable_fan_in_histogram","comparable_terminal_identity_change"):self.assertEqual(la[k],lb[k])
        x,y=check(qa),check(qb)
        self.assertEqual(x["joint_scope_turnover"]["lost"],1);self.assertEqual(y["joint_scope_turnover"]["retained"],1)
    def test_known_out_does_not_hide_unavailable(self):
        a=model();a["after"]["bridges"][0]["bid"]=None
        r=check(bind(a))
        self.assertIn({"states":["in","in","unavailable","out"],"count":1},r["shared_scope_patterns"])
        self.assertEqual(r["joint_scope_turnover"]["membership_unavailable"],1);self.assertEqual(r["joint_scope_turnover"]["lost"],0)
    def test_blocked_actual_terminal_and_added_removed(self):
        a=model();a["after"]["children"].pop();a["before"]["children"].pop(2);a["after"]["bridges"].append(copy.deepcopy(a["after"]["bridges"][0]))
        r=check(bind(a));self.assertEqual(r["roster"]["added"],1);self.assertEqual(r["roster"]["removed"],1);self.assertGreater(r["joint_scope_turnover"]["membership_unavailable"],0)
    def test_typed_scope_composite_signed_zero(self):
        a=model();a["terminal_identity_keys"]=["tid","kind"]
        for side in ("before","after"):
            for p in a[side]["parents"]:p["kind"]="literal"
        for key_scope in ([[False,"literal"]],[[0,"literal"]],[[-0.0,"literal"]],[[0.0,"literal"]]):
            check(bind(a,ts=key_scope))
        x=check(bind(a,ts=[[False,"literal"],[0,"literal"],[-0.0,"literal"],[0.0,"literal"]]))
        self.assertEqual(x["joint_scope_turnover"]["retained"],1)
    def test_empty_and_256_boundary(self):
        e=check(bind(model((),(),())));self.assertEqual(e["roster"]["shared"],0);self.assertEqual(e["shared_scope_patterns"],[])
        a=model([0]*256,[0]*256,(False,));r=check(bind(a));self.assertEqual(r["roster"]["shared"],256);self.assertEqual(sum(r["joint_scope_turnover"].values()),256)
    def test_seeded_direct_small(self):
        rng=random.Random(707)
        for _ in range(5):
            a=model([rng.randrange(4) for i in range(6)],[rng.randrange(4) for i in range(6)])
            if rng.randrange(2):a["before"]["parents"][0]["tid"]=None
            check(bind(a,bs=[["synthetic-bridge-0"],["synthetic-bridge-3"]],ts=[[False],[0]]))
    def test_invalid_scope_and_no_raw_keys(self):
        q=bind(model());r=get(CLI,q);self.assertNotIn(b"synthetic-bridge-",r);self.assertNotIn(b"synthetic-child-",r)
        for key,v in [("bridge_scope",[]),("bridge_scope",[["synthetic-bridge-0"],["synthetic-bridge-0"]]),("terminal_scope",[[None]]),("terminal_scope",[[False,0]]),("terminal_scope",[[0],[0]]),("terminal_scope",[[{}]]),("cohort_stdout_sha256","0"*64)]:
            z=copy.deepcopy(q);z[key]=v;x=run(CLI,z);self.assertEqual((x.returncode,x.stdout),(2,b""),key)
        for raw in (b'{"bridge_scope":[],"bridge_scope":[]}',b'\xff',b' '*1114113):
            x=run(CLI,raw);self.assertEqual((x.returncode,x.stdout),(2,b""))
    def test_four_pin_gates(self):
        q=bind(model())
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"portable_lattice/l07";root.mkdir(parents=True)
            rels=["terminal-cohort-continuity/cohort_continuity.py","observed-chain-continuity/observed_chain_continuity.py","typed-chain/typed_chain.py","foreign_key_audit.py","reference-scope-continuity/scope_continuity.py"]
            for rel in rels:
                p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy(L/rel,p)
            entry=root/rels[-1]
            for rel in rels[:-1]:
                p=root/rel;raw=p.read_bytes();p.write_bytes(raw+b"\nprint('UNREVIEWED_MARKER')\n")
                x=run(entry,q);self.assertEqual((x.returncode,x.stdout),(2,b""));self.assertNotIn(b"UNREVIEWED_MARKER",x.stderr);p.write_bytes(raw)
            self.assertEqual(run(entry,q).returncode,0)
if __name__=="__main__":unittest.main()

