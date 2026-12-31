"""Independent binary framing, pinned root projection, and actual CLI tests."""
import base64
import copy
import hashlib
import importlib
import json
import random
import struct
import subprocess
import sys
import unittest
import pathlib
import tempfile
from unittest.mock import patch

from portable_lattice.l05 import revision_audit as root
chain=importlib.import_module("portable_lattice.l05.payload-chain.payload_chain")

def h(data):return hashlib.sha256(data).hexdigest()
def canonical_hash(obj):return h(json.dumps(obj,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode("ascii"))
def frame(entity,sequence,rid,raw,prev):
    a,b=entity.encode(),rid.encode()
    data=b"pocket.lattice.l05.payload-chain.v1\x00"+struct.pack(">I",len(a))+a+struct.pack(">Q",sequence)+struct.pack(">I",len(b))+b+struct.pack(">Q",len(raw))+hashlib.sha256(raw).digest()+bytes.fromhex(prev)
    return h(data)

def entry(entity,sequence,rid,raw,prev):
    return {"sequence":sequence,"revision_id":rid,"payload_base64":base64.b64encode(raw).decode(),
            "payload_sha256":h(raw),"previous_entry_sha256":prev,"entry_sha256":frame(entity,sequence,rid,raw,prev)}

def request(payloads,anchor_seq=0,anchor=None,entity="e 𝄞"):
    anchor=anchor or h(b"synthetic anchor")
    out={"entity_id":entity,"anchor":{"sequence":anchor_seq,"entry_sha256":anchor},
         "expected_end":anchor_seq+len(payloads),"entries":[]}
    prev=anchor
    for idx,raw in enumerate(payloads,anchor_seq+1):
        row=entry(entity,idx,"r"+str(idx),raw,prev);out["entries"].append(row);prev=row["entry_sha256"]
    return out

def cli(q,raw=False):
    return subprocess.run([sys.executable,"-B","-m","portable_lattice.l05.payload-chain.payload_chain"],
                          input=q if raw else json.dumps(q).encode(),capture_output=True)

def root_projection(q):
    events=[{**{k:r[k] for k in ("sequence","revision_id","payload_sha256")},"entity_id":q["entity_id"]} for r in q["entries"]]
    windows=[{"entity_id":q["entity_id"],"start":q["anchor"]["sequence"]+1,"end":q["expected_end"]}] if q["expected_end"]>q["anchor"]["sequence"] else []
    return root.audit(events,windows)

class ChainTests(unittest.TestCase):
    def check(self,q):
        r=chain.audit(q);up=root_projection(q)
        self.assertEqual(r["legacy_coordinate_audit_sha256"],canonical_hash(up))
        self.assertEqual(r["legacy_coordinate_counts"],up["counts"])
        self.assertEqual(r["missing_ranges"],up["entities"][0]["missing_ranges"] if up["entities"] else [])
        c=r["counts"]
        self.assertEqual(c["observed_coordinates"]+c["missing_coordinates"],c["expected_coordinates"])
        self.assertEqual(c["anchored_coordinates"]+c["unanchored_self_consistent_coordinates"]+c["invalid_coordinates"],c["observed_coordinates"])
        return r

    def test_exact_binary_digest_and_complete_chain(self):
        q=request([b"",b"\x00\xff",b"\r\n", "é𝄞".encode(),b"same",b"same"])
        r=self.check(q)
        self.assertEqual(r["status"],"complete_relative_to_supplied_anchor")
        self.assertIsNone(r["first_break"])
        self.assertEqual(r["anchored_prefix"]["count"],6)
        self.assertTrue(r["verified_spans"][0]["anchored"])
        self.assertEqual(r["verified_spans"][0]["last_entry_sha256"],q["entries"][-1]["entry_sha256"])
        self.assertNotIn("payload_base64",json.dumps(r))
        self.assertNotIn("same",json.dumps(r))
        for row in q["entries"]:
            self.assertEqual(chain.entry_digest(q["entity_id"],row["sequence"],row["revision_id"],
                base64.b64decode(row["payload_base64"]),row["previous_entry_sha256"]),row["entry_sha256"])

    def test_tamper_wrong_anchor_recomputed_chain(self):
        q=request([b"secret-synthetic",b"b",b"c"])
        q["entries"][1]["payload_base64"]=base64.b64encode(b"B").decode()
        r=self.check(q)
        self.assertEqual(r["first_break"]["sequence"],2)
        self.assertIn("PAYLOAD_DIGEST_MISMATCH",r["first_break"]["reasons"])
        self.assertEqual(r["anchored_prefix"]["count"],1)
        self.assertEqual(r["counts"]["unanchored_self_consistent_coordinates"],1)
        forged=request([b"a",b"b",b"c"],anchor=h(b"forged"))
        forged["anchor"]["entry_sha256"]=h(b"pinned expected")
        r=self.check(forged)
        self.assertEqual(r["first_break"],{"sequence":1,"reasons":["ANCHOR_LINK_MISMATCH"]})
        self.assertEqual(r["anchored_prefix"]["count"],0)
        self.assertEqual(r["verified_spans"][0]["count"],3)
        self.assertFalse(r["verified_spans"][0]["anchored"])
        p=cli(forged)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),r)
        # Same anchor plus fully recomputed altered suffix also passes as a
        # consistency claim. There is no signature or independently pinned tip.
        original=request([b"original"])
        alternate=request([b"alternate"],anchor=original["anchor"]["entry_sha256"])
        self.assertNotEqual(original["entries"][0]["entry_sha256"],alternate["entries"][0]["entry_sha256"])
        for q in (original,alternate):
            report=self.check(q)
            self.assertIsNone(report["first_break"])
            self.assertFalse(report["source_authenticity_verified"])
            self.assertFalse(report["immutability_verified"])

    def test_intermediate_wrong_link_and_gap_no_bridge(self):
        q=request([b"a",b"b",b"c",b"d",b"e"])
        del q["entries"][1]
        r=self.check(q)
        self.assertEqual(r["first_break"],{"sequence":2,"reasons":["MISSING_COORDINATE"]})
        self.assertEqual(r["missing_ranges"],[[2,2]])
        self.assertEqual([(s["start"],s["end"],s["anchored"]) for s in r["verified_spans"]],[(1,1,True),(3,5,False)])
        # A valid self-hashed replacement linked to the wrong predecessor
        # is locally valid but cannot be anchored; its old successor breaks too.
        q=request([b"a",b"b",b"c"])
        q["entries"][1]=entry(q["entity_id"],2,"r2",b"b",h(b"wrong predecessor"))
        r=self.check(q)
        self.assertEqual(r["first_break"],{"sequence":2,"reasons":["PREVIOUS_LINK_MISMATCH"]})
        self.assertEqual([(s["start"],s["end"],s["anchored"]) for s in r["verified_spans"]],[(1,1,True),(2,2,False),(3,3,False)])

    def test_duplicate_and_conflict_coordinate_and_id(self):
        q=request([b"a",b"b",b"c",b"d"])
        q["entries"].append(copy.deepcopy(q["entries"][1]))
        q["entries"].append(entry(q["entity_id"],3,"other",b"X",q["entries"][1]["entry_sha256"]))
        q["entries"][3]=entry(q["entity_id"],4,"r1",b"d",q["entries"][2]["entry_sha256"])
        r=self.check(q)
        self.assertEqual(r["anchored_prefix"]["count"],0)
        self.assertEqual(r["first_break"]["sequence"],1) # later revision ID collision invalidates earlier identity
        self.assertIn("REVISION_ID_CONFLICT",r["first_break"]["reasons"])
        self.assertEqual(r["counts"]["invalid_coordinates"],4)
        self.assertEqual(r["legacy_coordinate_counts"]["identical_duplicates"],1)
        self.assertEqual(r["counts"]["duplicate_extra_rows"],2)

    def test_extreme_sequences_empty_and_order_invariance(self):
        q=request([b"x",b"y"],root.MAX_SEQUENCE-2)
        r=self.check(q)
        self.assertEqual(r["anchored_prefix"]["end"],root.MAX_SEQUENCE)
        q["entries"].reverse()
        self.assertEqual(self.check(q),r)
        q=request([],root.MAX_SEQUENCE)
        self.assertIsNone(self.check(q)["first_break"])
        q=request([]);q["expected_end"]=root.MAX_SEQUENCE
        r=self.check(q)
        self.assertEqual(r["counts"]["missing_coordinates"],root.MAX_SEQUENCE)
        self.assertEqual(r["missing_ranges"],[[1,root.MAX_SEQUENCE]])
        self.assertEqual(r["verified_spans"],[])

    def test_seeded_independent_spans_oracle(self):
        rng=random.Random(505)
        for _ in range(100):
            n=rng.randrange(1,25);q=request([bytes(rng.randrange(256) for _ in range(rng.randrange(12))) for i in range(n)])
            keep={i for i in range(1,n+1) if rng.randrange(3)}
            q["entries"]=[r for r in q["entries"] if r["sequence"] in keep]
            rng.shuffle(q["entries"])
            expected=[]
            for i in sorted(keep):
                if expected and expected[-1][1]==i-1:expected[-1][1]=i
                else:expected.append([i,i])
            r=self.check(q)
            self.assertEqual([(s["start"],s["end"]) for s in r["verified_spans"]],[tuple(x) for x in expected])
            prefix=next((i-1 for i in range(1,n+1) if i not in keep),n)
            self.assertEqual(r["anchored_prefix"]["count"],prefix)

    def test_invalid_transport_payload_and_bounds(self):
        mutations=[
          lambda q:q["entries"][0].update(payload_base64="!!!!"),
          lambda q:q["entries"][0].update(payload_base64="YQ==\n"),
          lambda q:q["entries"][0].update(payload_base64="YR=="),
          lambda q:q["entries"][0].update(sequence=True),
          lambda q:q["entries"][0].update(sequence=0),
          lambda q:q["entries"][0].update(sequence=root.MAX_SEQUENCE+1),
          lambda q:q["entries"][0].update(entry_sha256="A"*64),
          lambda q:q["entries"][0].update(extra="x"),
          lambda q:q["anchor"].update(sequence=-1),
          lambda q:q.update(expected_end=0),
          lambda q:q.update(entity_id=""),
          lambda q:q["entries"][0].update(revision_id="\ud800"),
          lambda q:q["entries"][0].update(payload_base64=base64.b64encode(b"x"*(chain.MAX_PAYLOAD_BYTES+1)).decode()),
          lambda q:q.update(entries=[q["entries"][0]]*(chain.MAX_ROWS+1)),
        ]
        for m in mutations:
            q=request([b"a"]);m(q)
            p=cli(q)
            self.assertEqual(p.returncode,2,p.stdout[:1000])
            self.assertEqual(p.stdout,b"")
            self.assertEqual(set(json.loads(p.stderr)),{"error"})
        for raw in (b'{"entity_id":null,"entity_id":null}',b'\xff',b'{"x":NaN}',b'{"x":1.0}',b" "*(chain.MAX_INPUT_BYTES+1)):
            p=cli(raw,raw=True);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")

    def test_exact_caps_actual_cli(self):
        q=request([b"x"*chain.MAX_PAYLOAD_BYTES])
        r=self.check(q)
        p=cli(q);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),r)
        raw=json.dumps(q).encode()
        p=cli(raw+b" "*(chain.MAX_INPUT_BYTES-len(raw)),raw=True)
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),r)
        q=request([b""]*chain.MAX_ROWS)
        self.assertEqual(self.check(q)["anchored_prefix"]["count"],chain.MAX_ROWS)
        block=b"x"*chain.MAX_PAYLOAD_BYTES
        q=request([block]*(chain.MAX_TOTAL_PAYLOAD_BYTES//len(block)))
        r=self.check(q)
        self.assertEqual(r["counts"]["supplied_payload_bytes"],chain.MAX_TOTAL_PAYLOAD_BYTES)
        p=cli(q);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),r)
        q=request([block]*(chain.MAX_TOTAL_PAYLOAD_BYTES//len(block))+[b"x"])
        p=cli(q);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")
        with patch.object(chain,"MAX_OUTPUT_BYTES",32):
            with self.assertRaises(chain.Refused):chain.audit(request([b"x"]))

    def test_dependency_pin_refuses_before_activation(self):
        # Disposable modified sibling: marker has no external side effects.
        # It MUST never run, even before ordinary argument validation.
        source=pathlib.Path(chain.__file__).read_bytes()
        dependency=pathlib.Path(root.__file__).read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            base=pathlib.Path(tmp)
            own=base/"portable_lattice/l05/payload-chain"
            own.mkdir(parents=True)
            (own/"payload_chain.py").write_bytes(source)
            dep=own.parent/"revision_audit.py"
            first,rest=dependency.split(b"\n",1)
            marker=b'print("UNREVIEWED_DEPENDENCY_MARKER")'
            self.assertGreaterEqual(len(first),len(marker))
            same_length=marker+b" "*(len(first)-len(marker))+b"\n"+rest
            self.assertEqual(len(same_length),len(dependency))
            dep.write_bytes(same_length)
            cmd=[sys.executable,"-B","-m","portable_lattice.l05.payload-chain.payload_chain"]
            wire=json.dumps(request([b"synthetic"])).encode()
            tampered=subprocess.run(cmd,input=wire,capture_output=True,cwd=base)
            self.assertEqual(tampered.returncode,2)
            self.assertEqual(tampered.stdout,b"")
            self.assertNotIn(b"UNREVIEWED_DEPENDENCY_MARKER",tampered.stderr)
            self.assertEqual(json.loads(tampered.stderr),{"error":"pinned_dependency_mismatch"})
            dep.write_bytes(dependency+b'\nprint("UNREVIEWED_DEPENDENCY_MARKER")\n')
            oversize=subprocess.run(cmd,input=wire,capture_output=True,cwd=base)
            self.assertEqual(oversize.returncode,2)
            self.assertEqual(oversize.stdout,b"")
            self.assertEqual(json.loads(oversize.stderr),{"error":"pinned_dependency_mismatch"})
            dep.unlink()
            missing=subprocess.run(cmd,input=wire,capture_output=True,cwd=base)
            self.assertEqual(missing.returncode,2)
            self.assertEqual(missing.stdout,b"")
            self.assertEqual(json.loads(missing.stderr),{"error":"pinned_dependency_mismatch"})
            dep.write_bytes(dependency)
            exact=subprocess.run(cmd,input=wire,capture_output=True,cwd=base)
            self.assertEqual(exact.returncode,0,exact.stderr)
            self.assertEqual(json.loads(exact.stdout),chain.audit(request([b"synthetic"])))

    def test_pinned_legacy_cli_boundary(self):
        for q in (request([b"x",b"y"],root.MAX_SEQUENCE-2),request([]),request([b"a",b"b",b"c"])):
            if q["expected_end"]==3:q["entries"].append(copy.deepcopy(q["entries"][0]))
            r=self.check(q)
            entries=[{**{k:x[k] for k in ("sequence","revision_id","payload_sha256")},"entity_id":q["entity_id"]} for x in q["entries"]]
            windows=[{"entity_id":q["entity_id"],"start":q["anchor"]["sequence"]+1,"end":q["expected_end"]}] if q["expected_end"]>q["anchor"]["sequence"] else []
            old=subprocess.run([sys.executable,"-B","-m","portable_lattice.l05.revision_audit"],input=json.dumps({"events":entries,"windows":windows}).encode(),capture_output=True)
            self.assertEqual(old.returncode,0,old.stderr)
            self.assertEqual(canonical_hash(json.loads(old.stdout)),r["legacy_coordinate_audit_sha256"])
            new=cli(q);self.assertEqual(new.returncode,0,new.stderr);self.assertEqual(json.loads(new.stdout),r)

if __name__=="__main__":unittest.main()
