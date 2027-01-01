import copy,json,random,struct,subprocess,sys,tempfile,unittest
from pathlib import Path
P=Path(__file__).resolve().parent
ENTRY=P/"observed_chain_continuity.py"
def run(x):
    return subprocess.run([sys.executable,"-I","-B",str(ENTRY)],input=json.dumps(x,separators=(",",":"),ensure_ascii=True).encode(),capture_output=True,timeout=30)
def base():
    return dict(child_keys=["fk"],bridge_keys=["id"],bridge_parent_keys=["target"],parent_keys=["pk"],child_identity_keys=["cid"],bridge_identity_keys=["bid"],terminal_identity_keys=["tid"],
      before=dict(children=[{"cid":"A","fk":1},{"cid":"B","fk":2},{"cid":"removed","fk":1}],bridges=[{"id":1,"bid":"B1","target":0},{"id":2,"bid":"B2","target":0}],parents=[{"pk":0,"tid":False},{"pk":1,"tid":0}]),
      after=dict(children=[{"cid":"A","fk":3},{"cid":"B","fk":2},{"cid":"added","fk":3}],bridges=[{"id":3,"bid":"B3","target":0},{"id":2,"bid":"B2","target":1}],parents=[{"pk":0,"tid":False},{"pk":1,"tid":0}]))
def got(x):
    p=run(x)
    assert p.returncode==0,p.stderr
    return json.loads(p.stdout)
def joint(r):
    return {tuple(x["states"]):x["count"] for x in r["shared_joint"]}
def token(v):
    return type(v).__name__,struct.pack(">d",v) if type(v) is float else v
def key(row,fields):
    if any(k not in row for k in fields):return "absent",None
    if any(row[k] is None for k in fields):return "null",None
    return "valid",tuple(token(row[k]) for k in fields)
def matches(r,keys,rows,other):
    st,k=key(r,keys)
    if st!="valid":return st,None
    a=[z for z in rows if key(z,other)==("valid",k)]
    return ("valid",a[0]) if len(a)==1 else ("ambiguous" if a else "orphan",None)
def unique(r,keys,rows):
    if r is None:return "unreached",None
    st,k=key(r,keys)
    if st!="valid":return st,None
    return ("valid",k) if sum(key(y,keys)==("valid",k) for y in rows)==1 else ("ambiguous",None)
def direct(req,side):
    t=req[side];out={}
    for c in t["children"]:
        bs,b=matches(c,req["child_keys"],t["bridges"],req["bridge_keys"])
        ts,p=matches(b,req["bridge_parent_keys"],t["parents"],req["parent_keys"]) if b is not None else ("blocked_upstream",None)
        out[key(c,req["child_identity_keys"])[1]]=(bs,ts,key(c,req["child_keys"]),unique(b,req["bridge_identity_keys"],t["bridges"]),key(b,req["bridge_parent_keys"]) if b is not None else ("unreached",None),unique(p,req["terminal_identity_keys"],t["parents"]))
    return out
def relation(a,b):
    return ("same" if a[1]==b[1] else "changed") if a[0]==b[0]=="valid" else "unavailable"
def oracle(req):
    from collections import Counter
    a,b=direct(req,"before"),direct(req,"after")
    return Counter((a[k][0],b[k][0],a[k][1],b[k][1],*(relation(a[k][i],b[k][i]) for i in range(2,6))) for k in a.keys()&b.keys())
class Tests(unittest.TestCase):
    def test_actual_bridge_change_terminal_stable_vs_target_change(self):
        r=got(base())
        self.assertEqual(r["roster"],{"before":3,"after":3,"shared":2,"removed":1,"added":1,"union":4})
        self.assertEqual(joint(r),{("valid","valid","valid","valid","changed","changed","same","same"):1,("valid","valid","valid","valid","same","same","changed","changed"):1})
        self.assertNotIn('"B1"',json.dumps(r))
    def test_blocked_withholds_reached_identity(self):
        x=base();x["after"]["bridges"].append(copy.deepcopy(x["after"]["bridges"][0]))
        r=got(x)
        self.assertEqual(joint(r),oracle(x))
        self.assertIn(("valid","ambiguous","valid","blocked_upstream","changed","unavailable","unavailable","unavailable"),joint(r))
    def test_reordered_records_and_actual_unique_identities(self):
        x=base();x["after"]=copy.deepcopy(x["before"])
        for a in x["after"].values():a.reverse()
        r=got(x)
        self.assertEqual(joint(r),{("valid","valid","valid","valid","same","same","same","same"):3})
    def test_identity_ambiguity_does_not_override_actual_valid(self):
        x=base();x["after"]["parents"][1]["tid"]=False
        r=got(x)
        self.assertEqual(joint(r),oracle(x))
        self.assertEqual(sum(n for k,n in joint(r).items() if k[2:4]==("valid","valid") and k[-1]=="unavailable"),2)
    def test_typed_identity_and_signed_zero(self):
        x=base()
        for side in ("before","after"):
            x[side]["children"]=[{"cid":True,"fk":1},{"cid":1,"fk":2},{"cid":1.0,"fk":2},{"cid":0.0,"fk":1},{"cid":-0.0,"fk":2}]
        r=got(x);self.assertEqual(r["roster"]["shared"],5);self.assertEqual(joint(r),oracle(x))
    def test_explicit_refusals_and_empty(self):
        for bad in ("duplicate","null","absent","badkeys","malformed","overcap"):
            x=base()
            if bad=="duplicate":x["after"]["children"].append(x["after"]["children"][0])
            elif bad=="null":x["after"]["children"][0]["cid"]=None
            elif bad=="absent":del x["after"]["children"][0]["cid"]
            elif bad=="badkeys":x["bridge_identity_keys"]=[]
            elif bad=="malformed":x["before"]["parents"][0]["ignored"]={}
            else:x["before"]["children"]=[{"cid":i,"fk":1} for i in range(257)]
            p=run(x);self.assertEqual((p.returncode,p.stdout),(2,b""),bad)
        x=base()
        for side in ("before","after"):
            for a in x[side].values():a.clear()
        r=got(x);self.assertEqual(r["roster"]["union"],0);self.assertEqual(r["shared_joint"],[])
    def test_seeded_direct_typed_oracle(self):
        rng=random.Random(7407);vals=[False,0,0.0,-0.0,1,True,"0",None]
        for n in range(24):
            x=base()
            for side in ("before","after"):
                x[side]=dict(children=[dict(cid=i,**({"fk":rng.choice(vals)} if rng.randrange(5) else {})) for i in range(rng.randrange(7))],bridges=[dict(id=rng.choice(vals),bid=rng.choice(vals),target=rng.choice(vals)) for i in range(7)],parents=[dict(pk=rng.choice(vals),tid=rng.choice(vals)) for i in range(7)])
            r=got(x);self.assertEqual(joint(r),oracle(x),n)
    def test_raw_and_maximum_child_boundary(self):
        x=base()
        for side in ("before","after"):
            x[side]["children"]=[{"cid":i,"fk":2} for i in range(256)]
        r=got(x)
        self.assertEqual(r["roster"]["shared"],256)
        self.assertEqual(joint(r),{("valid","valid","valid","valid","same","same","changed","changed"):256})
        for raw in (b'{"before":{},"before":{}}',b'{"x":NaN}',b'\xff',b' '*1048577):
            p=subprocess.run([sys.executable,"-I","-B",str(ENTRY)],input=raw,capture_output=True)
            self.assertEqual((p.returncode,p.stdout),(2,b""))
    def test_pin_refusal(self):
        import shutil
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/"l07";p=root/P.name;p.mkdir(parents=True)
            shutil.copy(ENTRY,p/ENTRY.name);shutil.copy(P.parent/"foreign_key_audit.py",root/"foreign_key_audit.py")
            (root/"typed-chain").mkdir();shutil.copy(P.parent/"typed-chain/typed_chain.py",root/"typed-chain/typed_chain.py")
            with (root/"typed-chain/typed_chain.py").open("ab") as f:f.write(b"\nprint('UNREVIEWED_MARKER')\n")
            result=subprocess.run([sys.executable,"-I","-B",str(p/ENTRY.name)],input=json.dumps(base()).encode(),capture_output=True)
            self.assertEqual((result.returncode,result.stdout),(2,b""));self.assertNotIn(b"UNREVIEWED_MARKER",result.stderr)
if __name__=="__main__":unittest.main()

