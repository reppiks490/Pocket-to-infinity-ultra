"""Actual fixed bridge CLI tests with independently checked mapping and stale states."""
import copy,hashlib,json,os,sys,subprocess,unittest,pathlib,types
from pathlib import Path
NAMES=("manual_pinned","migration_pinned","reference_repair","audit_manual","review_staleness","review_revalidation","example_builder","review_status_bridge")
def get_sources():
    if "AQ12C_SOURCES" in os.environ:return json.loads(os.environ["AQ12C_SOURCES"])
    return {n:Path(__file__).with_name(n+".py").read_text() for n in NAMES}
SRC=get_sources()
PINS={"audit_manual":"715d7880a6451c664bea8adcd88db15f274cfba17555a8b0a5b4fe673091f857","manual_pinned":"043f03924c02fa280b9fcdc6560924974e931afba703f305cb19ebb8570b7b53","migration_pinned":"3b01046fd134a7321249cc0d5dec7248fd4e0728f460f306f5d2b3ddcb13a0dd","reference_repair":"8dd2f6540e9d5288fe5dc7f77413f578df6d9fced3a4a290cade88eb0a29fdac","review_staleness":"98a53a248df4765e72418684406c09f3678dc9bddfcab72ccf9090ca3f9caa01","review_revalidation":"958ab9b3ed66f6c9af2ccd16ab375258cee6cbf94afa2d94b82cf878d7dc7faa"}
assert all(hashlib.sha256(SRC[k].encode()).hexdigest()==v for k,v in PINS.items())
BOOT="import os,json,sys,types,pathlib,hashlib\ns=json.loads(os.environ['AQ12C_SOURCES']);orig=pathlib.Path.read_bytes\ndef fixed(p):\n if str(p.parent)=='/aq12c_virtual' and p.stem in s:return s[p.stem].encode()\n return orig(p)\npathlib.Path.read_bytes=fixed\nfor n in ('manual_pinned','migration_pinned','reference_repair','audit_manual','review_staleness','review_revalidation','example_builder'):\n m=types.ModuleType(n);m.__file__='/aq12c_virtual/'+n+'.py';sys.modules[n]=m;exec(compile(s[n],m.__file__,'exec'),m.__dict__)\n__file__='/aq12c_virtual/review_status_bridge.py'\nexec(compile(s['review_status_bridge'],__file__,'exec'))"
if "AQ12C_SOURCES" in os.environ:
    # Explicit fixed reviewed source names; virtual read-only adjacent bytes only.
    _orig=pathlib.Path.read_bytes
    def _read(p):
        if str(p.parent)=="/aq12c_virtual" and p.stem in SRC:return SRC[p.stem].encode()
        return _orig(p)
    pathlib.Path.read_bytes=_read
    for n in NAMES[:-1]:
        m=types.ModuleType(n);m.__file__="/aq12c_virtual/"+n+".py";sys.modules[n]=m;exec(compile(SRC[n],m.__file__,"exec"),m.__dict__)
import example_builder as builder,review_staleness as st
def original():
    if "AQ12C_SOURCE_REVIEW" in os.environ:return json.loads(os.environ["AQ12C_SOURCE_REVIEW"])
    return json.loads(Path(__file__).with_name("example-source-review.json").read_text())
def invoke(q,raw=False):
    cmd=[sys.executable,"-c",BOOT] if "AQ12C_SOURCES" in os.environ else [sys.executable,str(Path(__file__).with_name("review_status_bridge.py"))]
    p=subprocess.run(cmd,input=(q if raw else json.dumps(q)).encode(),env=dict(os.environ,AQ12C_SOURCES=json.dumps(SRC)),capture_output=True,timeout=25)
    return p.returncode,json.loads(p.stdout)
def dig(o):return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.q=builder.build(original())
    def fresh(self):return copy.deepcopy(self.q)
    def test_exact_status_and_manual_refs(self):
        q=self.fresh();rc,o=invoke(q);self.assertEqual(rc,0,o)
        rows={(x["aq01_claim_id"],x["identity"]["scheme"],x["identity"]["value"]):x for x in o["associations"]}
        self.assertEqual(len(rows),4)
        for k in (("C","doi","10.1234/a"),("C","local","missing")):
            self.assertEqual(rows[k]["aq01_current_review_status"],"explicit_fresh_target_review")
            self.assertEqual(rows[k]["manual_review_state"],"requires_rereview")
            self.assertTrue(rows[k]["historical_aq01_review_stale"])
        self.assertEqual(rows[("C","local","x")]["aq01_current_review_status"],"historical_stale_no_fresh_review")
        self.assertEqual(rows[("D","local","z")]["aq01_current_review_status"],"historical_stale_no_fresh_review")
        self.assertEqual(rows[("D","local","z")]["manual_review_state"],"previous_exact_acknowledgement")
        self.assertEqual(o["unassociated_current_manual_references"],[{"claim_id":"unmapped","reference_index":0}])
        b=o["bridge_manual"];self.assertEqual(b["counts"]["broken"],q["manual_receipt"]["review_manual"]["counts"]["broken"])
        self.assertEqual(b["counts"]["resolved"],q["manual_receipt"]["review_manual"]["counts"]["resolved"]+4)
        self.assertFalse(o["automatic_review_migration"]);self.assertIn("not current manual approval",b["text"])
    def test_current_unreviewed_and_removed_fresh(self):
        r=original();r["historical_reviews"]=[x for x in r["historical_reviews"] if x["identity"]["value"]!="x"];r["fresh_reviews"]=[]
        q=builder.build(r);rc,o=invoke(q);self.assertEqual(rc,0,o)
        x=[x for x in o["associations"] if x["identity"]["value"]=="x"][0]
        self.assertEqual(x["aq01_current_review_status"],"current_unreviewed");self.assertIsNone(x["historical_review_sha256"])
        self.assertEqual(o["summary"]["explicit_fresh_target_review"],0)
    def test_exact_receipt_tamper(self):
        q=self.fresh();q["aq01_receipt"]["revalidation"][0]["fresh_review_sha256"]="0"*64;self.assertEqual(invoke(q),(2,{"error":"aq01_receipt_mismatch"}))
        q=self.fresh();q["manual_receipt"]["reference_ledger"][0]["review_state"]="unreviewed";self.assertEqual(invoke(q),(2,{"error":"manual_receipt_mismatch"}))
    def test_association_mismatch(self):
        for key,val,err in [("target_edition_sha256","0"*64,"target_edition_mismatch"),("manual_claim_sha256","0"*64,"manual_claim_digest_mismatch"),("evidence_sha256","0"*64,"manual_evidence_binding_mismatch"),("identity",{"scheme":"local","value":"not-present"},"target_identity_absent"),("aq01_claim_id","E","target_claim_absent")]:
            q=self.fresh();q["associations"][0][key]=val;self.assertEqual(invoke(q),(2,{"error":err}))
    def test_duplicate_and_bounds(self):
        q=self.fresh();q["associations"].append(copy.deepcopy(q["associations"][0]));self.assertEqual(invoke(q),(2,{"error":"duplicate_association"}))
        q=self.fresh();q["associations"]*=11;self.assertEqual(invoke(q),(2,{"error":"association_limit"}))
        q=self.fresh();q["associations"]=[];self.assertEqual(invoke(q),(2,{"error":"association_limit"}))
    def test_exact_40_association_boundary(self):
        q=self.fresh();m=q["manual_request"];c0=m["old"]["claims"][0];c1=m["new"]["claims"][0];r0=m["reviews"][0]
        base=[a for a in q["associations"] if a["manual_claim_id"]=="c"];d=[a for a in q["associations"] if a["manual_claim_id"]=="d"][0]
        m["old"]["claims"]=[m["old"]["claims"][1]];m["new"]["claims"]=[m["new"]["claims"][1]];m["reviews"]=[m["reviews"][1]];q["associations"]=[d]
        for i in range(13):
            cid="c"+str(i);a=copy.deepcopy(c0);b=copy.deepcopy(c1);a["id"]=cid;b["id"]=cid
            m["old"]["claims"].append(a);m["new"]["claims"].append(b)
            rv=copy.deepcopy(r0);rv["claim_id"]=cid;rv["claim_sha256"]=dig(a);m["reviews"].append(rv)
            for x in base:
                y=copy.deepcopy(x);y["manual_claim_id"]=cid;y["manual_claim_sha256"]=dig(b);q["associations"].append(y)
        q["manual_receipt"]=st.report(m)
        rc,o=invoke(q);self.assertEqual(rc,0,o.get("error"));self.assertEqual(len(o["associations"]),40)
        self.assertEqual(o["summary"]["explicit_fresh_target_review"],26)
        self.assertEqual(o["summary"]["historical_stale_no_fresh_review"],14)
    def test_wrong_statement_even_with_updated_hash(self):
        q=self.fresh();m=q["manual_request"];c=m["new"]["claims"][0];c["statement"]="Different synthetic assertion";q["manual_receipt"]=st.report(m)
        for a in q["associations"]:
            if a["manual_claim_id"]=="c":a["manual_claim_sha256"]=dig(c)
        self.assertEqual(invoke(q),(2,{"error":"claim_statement_mismatch"}))
    def test_wrong_baseline_even_with_rehashed_valid_projection(self):
        q=self.fresh();m=q["manual_request"]
        for ed in ("old","new"):
            ev=m[ed]["evidence"][0];br=json.loads(ev["receipt_json"]);br["manual_input"]["title"]="Different valid projection"
            raw=json.dumps(br,sort_keys=True,separators=(",",":"))+"\n";h=hashlib.sha256(raw.encode()).hexdigest()
            ev["receipt_json"]=raw;ev["sha256"]=h
            for c in m[ed]["claims"]:c["references"][0]["sha256"]=h
        for b,c in zip(m["reviews"],m["old"]["claims"]):
            b["claim_sha256"]=dig(c);b["reference_sha256"]=dig(c["references"][0]);b["evidence_sha256"]=h
        q["manual_receipt"]=st.report(m)
        for a in q["associations"]:
            c=next(x for x in m["new"]["claims"] if x["id"]==a["manual_claim_id"])
            a["manual_claim_sha256"]=dig(c);a["evidence_sha256"]=h
        self.assertEqual(invoke(q),(2,{"error":"revision_baseline_mismatch"}))
    def test_lexical_and_reproducible(self):
        self.assertEqual(invoke('{"schema":"a","schema":"b"}',True),(2,{"error":"duplicate_json_key"}))
        self.assertEqual(invoke("x"*(2*1024*1024+1),True),(2,{"error":"input_limit"}))
        self.assertEqual(invoke(self.fresh()),invoke(self.fresh()))
if __name__=="__main__":unittest.main()
