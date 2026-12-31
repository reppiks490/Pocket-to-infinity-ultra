import copy,hashlib,json,random,struct,subprocess,sys,tempfile,shutil,py_compile
from collections import Counter
from pathlib import Path
import unittest
import chain_impact as m

def req(children,b0,p0,b1,p1):
    return dict(children=children,child_identity_keys=["id","kind"],terminal_identity_keys=["tid","tag"],
                child_keys=["b","bk"],bridge_keys=["b","bk"],bridge_parent_keys=["p","pk"],parent_keys=["p","pk"],
                before=dict(bridges=b0,parents=p0),after=dict(bridges=b1,parents=p1))
def t(v):
    return (type(v).__name__,struct.pack(">d",v) if type(v) is float else v)
def key(row,fields):
    if any(k not in row for k in fields):return "absent",None
    if any(row[k] is None for k in fields):return "null",None
    return "valid",tuple(t(row[k]) for k in fields)
def lookup(row,fields,targets,keys):
    status,k=key(row,fields)
    if status!="valid":return status,None
    hits=[i for i,v in enumerate(targets) if key(v,keys)==("valid",k)]
    return ("valid",hits[0]) if len(hits)==1 else ("ambiguous",None) if hits else ("orphan",None)
def direct(q,s,c):
    snap=q[s];bs,bi=lookup(c,q["child_keys"],snap["bridges"],q["bridge_keys"])
    if bi is None:return (bs,None,"blocked_upstream",None,"unavailable",None,None)
    ts,ti=lookup(snap["bridges"][bi],q["bridge_parent_keys"],snap["parents"],q["parent_keys"])
    if ti is None:return (bs,bi,ts,None,"unavailable",None,None)
    r=snap["parents"][ti];status,k=key(r,q["terminal_identity_keys"])
    if status=="valid" and sum(key(x,q["terminal_identity_keys"])==(status,k) for x in snap["parents"])!=1:status="ambiguous"
    return (bs,bi,ts,ti,status,k if status=="valid" else None,tuple(sorted((k,t(v)) for k,v in r.items())))
def fixture():
    children=[dict(id="x",kind=True,b=1,bk="a"),dict(id="x",kind=1,b=True,bk="a"),dict(id="z",kind=1.0,b=-0.0,bk="a")]
    b=[dict(b=1,bk="a",p=1,pk="q"),dict(b=True,bk="a",p=True,pk="q"),dict(b=-0.0,bk="a",p=-0.0,pk="q")]
    p=[dict(p=1,pk="q",tid="T",tag=1,label="old"),dict(p=True,pk="q",tid="T",tag=True,label="old"),dict(p=-0.0,pk="q",tid="T",tag=-0.0,label="old")]
    bb=copy.deepcopy(b[::-1]);pp=copy.deepcopy(p[::-1]);pp[0]["label"]="new";pp[1]["tag"]=1.0
    return req(children,b,p,bb,pp)
class Tests(unittest.TestCase):
    def check(self,q):
        z=m.audit(q);counts=Counter()
        self.assertEqual(len(z["children"]),len(q["children"]))
        for r in z["children"]:
            c=q["children"][r["child_index"]];a,b=[direct(q,s,c) for s in ("before","after")]
            for label,v in (("before",a),("after",b)):
                w=r[label]
                self.assertEqual(tuple(w[x] for x in ("bridge_status","bridge_index","terminal_status","terminal_parent_index","terminal_identity_status")),v[:5])
            expected="unavailable" if a[5] is None or b[5] is None else "same" if a[5]==b[5] else "changed"
            self.assertEqual(r["terminal_identity_change"],expected)
            content="unavailable" if a[6] is None or b[6] is None else "same" if a[6]==b[6] else "changed"
            self.assertEqual(r["reached_terminal_row_content_change"],content)
            counts[(a[0],a[2],b[0],b[2])]+=1
        self.assertEqual({(x["before_bridge_status"],x["before_terminal_status"],x["after_bridge_status"],x["after_terminal_status"]):x["count"] for x in z["transitions"]},dict(counts))
        return z
    def test_reorder_label_and_typed_id(self):
        z=self.check(fixture());r=z["children"]
        self.assertEqual(r[0]["terminal_identity_change"],"same")
        self.assertTrue(r[0]["terminal_index_moved"])
        self.assertEqual(r[1]["terminal_identity_change"],"changed")
        self.assertEqual(r[2]["terminal_identity_change"],"same")
        self.assertEqual(r[2]["reached_terminal_row_content_change"],"changed")
        self.assertEqual(len(set(x["child_identity_sha256"] for x in r)),3)
    def test_blocked_missing_ambiguous(self):
        q=fixture();q["after"]["bridges"].append(copy.deepcopy(q["after"]["bridges"][1]))
        q["after"]["parents"]=[x for x in q["after"]["parents"] if type(x["p"]) is not int]
        q["after"]["bridges"][0]["p"]=None
        z=self.check(q);self.assertEqual([x["after"]["terminal_status"] for x in z["children"]],["orphan","blocked_upstream","null"])
    def test_terminal_identity_ambiguity(self):
        q=fixture();q["after"]["parents"][0].pop("tid")
        q["before"]["parents"][0]["tid"]="same";q["before"]["parents"][1]["tid"]="same";q["before"]["parents"][1]["tag"]=1
        z=self.check(q);self.assertEqual(z["children"][0]["before"]["terminal_identity_status"],"ambiguous");self.assertEqual(z["children"][2]["after"]["terminal_identity_status"],"absent")
    def test_signed_zero_identity_and_index_independent(self):
        c=[dict(id="same",kind=0.0,b=0.0,bk="a"),dict(id="same",kind=-0.0,b=-0.0,bk="a")]
        b=[dict(b=0.0,bk="a",p="first",pk="q"),dict(b=-0.0,bk="a",p="second",pk="q")]
        p=[dict(p="first",pk="q",tid="t",tag=0.0),dict(p="second",pk="q",tid="t",tag=-0.0)]
        after=copy.deepcopy(p);after[0]["tag"]=1.0
        q=req(c,b,p,b,after);z=self.check(q)
        self.assertNotEqual(z["children"][0]["child_identity_sha256"],z["children"][1]["child_identity_sha256"])
        self.assertEqual(z["children"][0]["terminal_identity_change"],"changed")
        self.assertFalse(z["children"][0]["terminal_index_moved"])
        q["children"].reverse();v=self.check(q)
        self.assertEqual({r["child_identity_sha256"]:r["terminal_identity_change"] for r in z["children"]},{r["child_identity_sha256"]:r["terminal_identity_change"] for r in v["children"]})
    def test_seeded(self):
        rng=random.Random(9831);values=[True,1,1.0,0,0.0,-0.0,"1",None]
        for n in range(120):
            c=[dict(id=str(i),kind=i,b=rng.choice(values),bk=rng.choice(["a","b"])) for i in range(rng.randrange(8))]
            snaps=[]
            for w in range(2):
                b=[dict(b=rng.choice(values),bk=rng.choice(["a","b"]),p=rng.choice(values),pk="x") for i in range(rng.randrange(8))]
                p=[dict(p=rng.choice(values),pk="x",tid=str(i),tag=rng.choice(values)) for i in range(rng.randrange(8))]
                snaps.extend([b,p])
            self.check(req(c,*snaps))
    def test_refusals(self):
        q=fixture()
        for mutate in (lambda x:x["children"].append(copy.deepcopy(x["children"][0])),lambda x:x["children"][0].pop("id"),lambda x:x["children"][0].update(id=None),lambda x:x.update(child_identity_keys=[]),lambda x:x.update(terminal_identity_keys=["tid","tid"]),lambda x:x["after"].update(extra=[]),lambda x:x["after"]["parents"][0].update(unused={"bad":1})):
            b=copy.deepcopy(q);mutate(b)
            with self.assertRaises(ValueError):m.audit(b)
    def test_boundary_cli(self):
        c=[dict(id=i,kind=True,b=i,bk="q") for i in range(256)]
        b=[dict(b=i,bk="q",p=i,pk="q") for i in range(256)]
        p=[dict(p=i,pk="q",tid=i,tag=True) for i in range(256)]
        q=req(c,b,p,b,p[::-1]);z=m.audit(q);self.assertEqual(len(z["children"]),256);self.assertEqual(z["work"]["nested_pair_upper_bound"],524288)
        cli=Path(__file__).with_name("chain_impact.py");raw=json.dumps(q).encode()
        v=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True);self.assertEqual(v.returncode,0,v.stderr);self.assertEqual(json.loads(v.stdout),z)
        q=req([],[],[],[],[]);raw=json.dumps(q).encode()
        v=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw+b" "*(1048576-len(raw)),capture_output=True);self.assertEqual(v.returncode,0,v.stderr)
        for raw in (b'{"children":[],"children":[]}',b'\xff',b' '*1048577):
            v=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True);self.assertEqual(v.returncode,2);self.assertEqual(v.stdout,b"")
        c.append(dict(id=256,kind=True,b=0,bk="q"))
        with self.assertRaises(ValueError):m.audit(req(c,b,p,b,p))
    def test_dependency_gate(self):
        here=Path(__file__).resolve().parent;root=here.parents[2]
        paths=["portable_lattice/l07/foreign_key_audit.py","portable_lattice/l07/typed-chain/typed_chain.py","portable_lattice/l07/chain-impact/chain_impact.py"]
        raw=json.dumps(fixture()).encode()
        with tempfile.TemporaryDirectory() as td:
            dst=Path(td)
            for rel in paths:
                p=dst/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/rel,p)
            cli=dst/paths[-1]
            good=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True);self.assertEqual(good.returncode,0,good.stderr)
            for rel in paths[:-1]:
                dep=dst/rel;original=dep.read_bytes()
                dep.write_bytes(original+b'\nprint("BENIGN_PYC")\n');py_compile.compile(str(dep),doraise=True,invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH);dep.write_bytes(original)
                p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True);self.assertEqual(p.stdout,good.stdout);self.assertEqual(p.returncode,0)
                dep.write_bytes(original+b'\nprint("BENIGN_TAMPER")\n')
                p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True);self.assertEqual(p.stdout,b"");self.assertEqual(p.returncode,2);self.assertEqual(json.loads(p.stderr)["error"],"DEPENDENCY_MISMATCH")
                dep.unlink()
                p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True);self.assertEqual(p.stdout,b"");self.assertEqual(p.returncode,2);dep.write_bytes(original)
if __name__=="__main__":unittest.main()
