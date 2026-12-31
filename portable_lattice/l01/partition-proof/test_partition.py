"""Independent physical-line fixture builder and direct row profile oracle."""
import base64,copy,hashlib,json,random,subprocess,sys
from collections import Counter
from pathlib import Path
import unittest
import partition_proof as m
from portable_lattice.l01.chunks import schema_chunks

def digest(b):return hashlib.sha256(b).hexdigest()
def b64(b):return base64.b64encode(b).decode()
def physical(raw):
    # Exact LF segments, preserve CRLF and final unterminated record.
    lines=raw.split(b"\n")
    return [x+b"\n" for x in lines[:-1]]+([lines[-1]] if lines[-1] else [])
def make(a,b,partitions,accepted_a,accepted_b,policy="accepted_only"):
    sources=[a,b];lines=list(map(physical,sources));ans=[]
    for idx,spans in enumerate(partitions):
        item={"chunk_id":"p-"+str(idx)}
        pairs=[]
        for w,span in enumerate(spans):
            start,end=span;seg=b"".join(lines[w][start:end])
            item[("before","after")[w]]=dict(byte_start=sum(map(len,lines[w][:start])),byte_end=sum(map(len,lines[w][:end])),ordinal_start=start+1,ordinal_end=end+1,sha256=digest(seg))
            pairs.append([r for j,r in (accepted_a,accepted_b)[w] if start<=j<end])
        item["receipt"]=schema_chunks.produce(item["chunk_id"],*pairs);ans.append(item)
    return dict(policy=policy,before_base64=b64(a),after_base64=b64(b),chunks=ans)
def direct(rows,field):
    c=Counter()
    for r in rows:
        if field not in r:continue
        v=r[field];c[{type(None):"null",bool:"boolean",int:"integer",float:"real",str:"string"}[type(v)]]+=1
    p=sum(c.values())
    return dict(present=p,absent=len(rows)-p,null=c.pop("null",0),types=dict(c),required_observed=p==len(rows) if rows else None)
class Tests(unittest.TestCase):
    def check(self,q,a,b):
        z=m.audit(q)
        self.assertTrue(z["partition_proof_verified"])
        self.assertFalse(z["source_authenticity_verified"])
        self.assertEqual(z["before"]["accepted"],len(a));self.assertEqual(z["after"]["accepted"],len(b))
        for side,rows in (("before",a),("after",b)):
            self.assertEqual(z[side]["lines"],z[side]["accepted"]+z[side]["rejected"])
            fs={r["field"]:r[side] for r in z["schema_result"]["fields"]}
            self.assertEqual(fs,{field:direct(rows,field) for field in {k for row in a+b for k in row}})
        return z
    def test_crlf_invalid_absent_whole_chunk(self):
        a=b'{"x":null}\r\n\xff\n{"y":true}\n{"x":1.0}'
        b='{"x":"é"}\r\n{"z":1}\n'.encode()
        aa=[(0,{"x":None}),(2,{"y":True}),(3,{"x":1.0})];bb=[(0,{"x":"é"}),(1,{"z":1})]
        q=make(a,b,[((0,2),(0,1)),((2,3),(1,2)),((3,4),(2,2))],aa,bb)
        z=self.check(q,[r for _,r in aa],[r for _,r in bb])
        self.assertEqual(z["before"]["rejected"],1);self.assertEqual(z["before"]["source_sha256"],digest(a))
        self.assertEqual(z["chunks"][0]["before"]["rejected"],1)
        self.assertNotIn("base64",json.dumps(z))
        self.assertNotIn("é",json.dumps(z))
        with self.assertRaises(ValueError):m.audit(dict(q,policy="strict"))
    def test_forged_self_consistent_rehash(self):
        q=make(b'{"x":1}\n',b'{"x":2}\n',[((0,1),(0,1))],[(0,{"x":1})],[(0,{"x":2})])
        fake=schema_chunks.produce("p-0",[{"x":"false type"}],[{"x":2}])
        self.assertTrue(schema_chunks.merge(["p-0"],[fake])["receipt_count_conservation_verified"])
        q["chunks"][0]["receipt"]=fake
        with self.assertRaises(ValueError):m.audit(q)
    def test_gap_overlap_reorder_duplicate(self):
        q=make(b'{"x":1}\n{"x":2}\n',b'{}\n',[((0,1),(0,1)),((1,2),(1,1))],[(0,{"x":1}),(1,{"x":2})],[(0,{})])
        edits=[]
        for fn in (
          lambda v:v["chunks"].reverse(),lambda v:v["chunks"].pop(),
          lambda v:v["chunks"].append(copy.deepcopy(v["chunks"][0])),
          lambda v:v["chunks"][1]["before"].update(byte_start=0),
          lambda v:v["chunks"][1]["before"].update(ordinal_start=3),
          lambda v:v["chunks"][0]["before"].update(byte_end=1),
          lambda v:v["chunks"][1].update(chunk_id="p-0"),
          lambda v:v["chunks"][0]["before"].update(sha256="0"*64),
          lambda v:v["chunks"][0]["before"].update(byte_start=False),
          lambda v:v.update(before_base64=b64(b'{"x":8}\n{"x":2}\n')),
        ):
            v=copy.deepcopy(q);fn(v);edits.append(v)
        for v in edits:
            with self.subTest(v=v),self.assertRaises(ValueError):m.audit(v)
    def test_empty_and_all_rejected(self):
        z=self.check(make(b"",b"",[((0,0),(0,0))],[],[]),[],[])
        self.assertFalse(z["schema_result"]["comparison_available"])
        self.check(make(b'\n\xff',b'{}',[((0,2),(0,1))],[],[(0,{})]),[],[{}])
    def test_l01_incompatible_not_silent(self):
        a=b'{"x":9007199254740992}\n';q=make(a,b"",[((0,1),(0,0))],[],[])
        with self.assertRaises(ValueError):m.audit(q)
    def test_seeded_partition_oracle(self):
        rng=random.Random(19844)
        for case in range(100):
            data=[];accepted=[]
            for w in range(2):
                rows=[];raw=[]
                for i in range(rng.randrange(1,12)):
                    if rng.randrange(5)==0:raw.append(b"bad\n");continue
                    r={k:rng.choice([None,True,0,1.5,"é"]) for k in "xyz" if rng.randrange(2)}
                    rows.append((i,r));raw.append(json.dumps(r,ensure_ascii=False).encode()+(b"\r\n" if i%2 else b"\n"))
                data.append(b"".join(raw));accepted.append(rows)
            n=list(map(lambda raw:len(physical(raw)),data))
            split=[rng.randrange(x+1) for x in n]
            spans=[((0,split[0]),(0,split[1])),((split[0],n[0]),(split[1],n[1]))]
            spans=[s for s in spans if any(a<b for a,b in s)]
            self.check(make(*data,spans,*accepted),*[ [r for _,r in ar] for ar in accepted])
    def test_duplicate_physical_rows_and_max_chunks(self):
        raw=b'{"x":2}\n'*32
        rows=[(i,{"x":2}) for i in range(32)]
        spans=[((i,i+1),(0,0)) for i in range(32)]
        q=make(raw,b"",spans,rows,[])
        z=self.check(q,[r for _,r in rows],[])
        self.assertEqual(len(z["chunks"]),32)
        q=make(raw+b'{"x":2}\n',b"",spans+[((32,33),(0,0))],rows+[(32,{"x":2})],[])
        with self.assertRaises(ValueError):m.audit(q)
    def test_boundary_and_real_cli(self):
        a=b"{}\n"*1000;rows=[(i,{}) for i in range(1000)]
        q=make(a,b"",[((0,1000),(0,0))],rows,[],policy="strict")
        z=self.check(q,[{}]*1000,[]);self.assertEqual(z["before"]["lines"],1000)
        cli=Path(__file__).with_name("partition_proof.py")
        p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=json.dumps(q).encode(),capture_output=True)
        self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),z)
        raw=json.dumps(q).encode()
        p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw+b" "*(8388608-len(raw)),capture_output=True)
        self.assertEqual(p.returncode,0);self.assertEqual(json.loads(p.stdout),z)
        forged=copy.deepcopy(q)
        forged["chunks"][0]["receipt"]=schema_chunks.produce("p-0",[{"not_in_source":1}]*1000,[])
        self.assertTrue(schema_chunks.merge(["p-0"],[forged["chunks"][0]["receipt"]])["receipt_count_conservation_verified"])
        p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=json.dumps(forged).encode(),capture_output=True)
        self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        for raw in (b'{"policy":"strict","policy":"x"}',b'\xff',b' '*8388609,b'{"chunks":[],"before_base64":"!","after_base64":"","policy":"strict"}'):
            p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=raw,capture_output=True)
            self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        over=make(a,b"",[((0,1000),(0,0))],rows,[])
        over["before_base64"]=b64(a+b"{}\n")
        with self.assertRaises(ValueError):m.audit(over)
if __name__=="__main__":unittest.main()
