"""Test actual CLI and compare independent partition composition with reviewed L01."""
import copy
import hashlib
import json
from pathlib import Path
import random
import subprocess
import sys
import unittest
from portable_lattice.l01.chunks import schema_chunks as subject
from portable_lattice.l01.schema_drift import compare

FILE=Path(__file__).with_name("example.produce.json")
def cli(value):
    raw=value if isinstance(value,bytes) else json.dumps(value).encode()
    return subprocess.run([sys.executable,"-m","portable_lattice.l01.chunks.schema_chunks"],
                          input=raw,capture_output=True,check=False)
def produce(id,b,a):
    p=cli({"operation":"produce","chunk_id":id,"before":b,"after":a})
    if p.returncode:raise AssertionError(p.stderr)
    return json.loads(p.stdout)
def seal(receipt):
    body={k:v for k,v in receipt.items() if k!="receipt_sha256"}
    receipt["receipt_sha256"]=hashlib.sha256(json.dumps(body,sort_keys=True,ensure_ascii=True,
        separators=(",",":"),allow_nan=False).encode()).hexdigest()
    return receipt
def merge(receipts,ids):
    return cli({"operation":"merge","expected_chunk_ids":ids,"receipts":receipts})

class ChunkTest(unittest.TestCase):
    def test_cli_and_semantic_parity(self):
        first=json.loads(FILE.read_bytes())
        second={"before":[{"a":None,"older":"x"},{"new":False}],"after":[{"only":4},{}]}
        a=produce(first["chunk_id"],first["before"],first["after"])
        b=produce("chunk-b",second["before"],second["after"])
        p=merge([a,b],["chunk-b","chunk-a"])
        self.assertEqual(p.returncode,0,p.stderr)
        out=json.loads(p.stdout)
        self.assertEqual(out["result"],compare(first["before"]+second["before"],
                                               first["after"]+second["after"]))
        self.assertEqual((out["rows_before"],out["rows_after"]),(3,4))
        self.assertFalse(out["disjointness_verified"])
        self.assertFalse(out["source_completeness_verified"])
        self.assertNotIn(b"synthetic-value-not-to-echo",p.stdout)
        self.assertNotIn(b"synthetic-value-not-to-echo",cli(first).stdout)
        self.assertEqual(p.stdout,merge([b,a],["chunk-a","chunk-b"]).stdout)

    def test_empty_and_fields_absent_from_whole_chunk(self):
        a=subject.produce("one",[{},{}],[{"x":None}])
        b=subject.produce("two",[{"y":1}],[])
        out=subject.merge(["one","two"],[a,b])
        self.assertEqual(out["result"],compare([{}, {}, {"y":1}],[{"x":None}]))
        self.assertEqual(subject.merge(["z"],[subject.produce("z",[],[])])["result"],compare([],[]))

    def test_random_small_monolithic_control(self):
        rng=random.Random(2026)
        for iteration in range(100):
            bs=[];afs=[];pieces=[]
            for k in range(rng.randrange(1,8)):
                def rows():
                    values=[None,True,False,1,1.0,-2,"s"]
                    return [{name:rng.choice(values) for name in ["a","b","c","d"]
                             if rng.randrange(2)} for _ in range(rng.randrange(5))]
                b,a=rows(),rows()
                bs.extend(b);afs.extend(a)
                pieces.append(subject.produce(str(k),b,a))
            observed=subject.merge([str(k) for k in range(len(pieces))],list(reversed(pieces)))
            self.assertEqual(observed["result"],compare(bs,afs),iteration)

    def test_duplicate_invalid_and_tamper_refusal(self):
        a=subject.produce("x",[{"k":1}],[{"k":None}])
        variants=[]
        def mutate(fn,reseal=True):
            b=copy.deepcopy(a);fn(b)
            return seal(b) if reseal else b
        variants.extend([
            mutate(lambda b:b["fields"][0]["before"]["types"].update(integer=2),False),
            mutate(lambda b:b["fields"][0]["before"]["types"].update(integer=2)),
            mutate(lambda b:b["fields"][0]["before"].update(absent=1)),
            mutate(lambda b:b["fields"][0]["before"].update(null=1)),
            mutate(lambda b:b.update(rows_before=True)),
            mutate(lambda b:b.update(rows_after=1001)),
            mutate(lambda b:b["fields"].append(b["fields"][0])),
            mutate(lambda b:b["fields"][0]["after"]["types"].update(script=1)),
            mutate(lambda b:b["fields"][0]["before"]["types"].update(integer=0)),
            mutate(lambda b:b.update(input_sha256="bad")),
            mutate(lambda b:b.update(extra="bad")),
        ])
        for b in variants:
            p=merge([b],["x"]);self.assertEqual((p.returncode,p.stdout),(2,b""))
        for receipts,ids in [([a,a],["x"]),([a],["x","y"]),([a],["x","x"]),([],[]),([a],["y"])]:
            p=merge(receipts,ids);self.assertEqual((p.returncode,p.stdout),(2,b""))
        a=subject.produce("a",[{}]*1000,[])
        b=subject.produce("b",[{}],[])
        p=merge([a,b],["a","b"]);self.assertEqual((p.returncode,p.stdout),(2,b""))

    def test_strict_produce_parse(self):
        spec=json.loads(FILE.read_bytes())
        bad=[b'{"operation":"produce","operation":"merge"}',b'\xff',b'{"operation":"produce","before":[{"k":NaN}]}',
             b' '*(subject.MAX_BYTES+1)]
        for k,v in [("operation","unknown"),("chunk_id",""),("chunk_id","x"*129),
                    ("before",[{"k":[]}]),("before",[{"k":9007199254740992}]),
                    ("after",[{"k":None}]*1001),("after",{}),("extra",0)]:
            v1=dict(spec);v1[k]=v;bad.append(json.dumps(v1).encode())
        for raw in bad:
            p=cli(raw);self.assertEqual((p.returncode,p.stdout),(2,b""))
            self.assertEqual(json.loads(p.stderr)["error"]["code"],"INVALID_INPUT")

    def test_hash_is_not_authenticity(self):
        a=subject.produce("x",[{"k":1}],[{"k":None}])
        # A self-consistent altered body and valid replacement hash cannot prove original source.
        a["fields"][0]["before"]["types"]={"boolean":1}
        seal(a)
        out=subject.merge(["x"],[a])
        self.assertFalse(out["receipt_authenticity_verified"])
        self.assertEqual(out["result"],compare([{"k":True}],[{"k":None}]))

if __name__=="__main__":
    unittest.main()
