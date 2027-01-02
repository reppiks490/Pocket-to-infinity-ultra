"""Fixed producer recomputation, static semantic table and refusal controls."""
import base64
import copy
import hashlib
import importlib
import json
import random
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

comp=importlib.import_module("portable_lattice.l19.contract-dossier.companion")
contract=comp._CONTRACT
dossier=comp._DOSSIER

def h(b):return hashlib.sha256(b).hexdigest()
def ascii_canon(o):return json.dumps(o,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def utf8_canon(o):return json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode("utf-8")
def source(raw):
    receipt=contract.l16.quarantine(raw)
    return {"source_base64":base64.b64encode(raw).decode(),"source_sha256":h(raw),
            "accepted_sha256":h(utf8_canon(receipt["accepted"])),
            "contract":{"fields":[{"name":"a <script>","types":["integer"],"required":True,"nullable":False}],
                        "unknown_fields":"reject"}}
def a_section(label,dim,req,result):
    binding={"source_id":label,"dimension":dim,"request":req}
    return {**binding,"source_binding_sha256":h(ascii_canon(binding)),
            "receipt_sha256":None if result is None else h(ascii_canon(result))}
def a_input():
    g={"start":"2026-01-01T00:00:00Z","end":"2026-01-01T00:00:04Z","step_seconds":2,"observations":["2026-01-01T00:00:00Z"]}
    i={"window":[0,5],"intervals":[{"id":"x","start":0,"end":2}]}
    f={"group_id":"g","claims":[{"measurement_id":"m","window_start":g["start"],"window_end":g["end"],"unit":"µm <x>","source_id":s,"revision_id":"r","lower":a,"upper":b} for s,a,b in [("a","0","1"),("b","1","2"),("c","3","4")]]}
    return {"grid":a_section("UTC <p>","utc_grid_points",g,dossier.coverage(**g)),
            "interval":a_section("Duration","caller_integer_duration_units",i,dossier.analyze(**i)),
            "frontier":a_section("Bounds","closed_measurement_bounds",f,dossier.frontier_audit(f))}
def wrap(label,dim,req,result,canonical):
    binding={"source_id":label,"dimension":dim,"request":req}
    return {**binding,"source_binding_sha256":h(ascii_canon(binding)),
            "request_sha256":h(canonical(req)),"receipt_sha256":h(canonical(result))}
def fixture(raw=b'{"a <script>":1}\n{"a <script>":"private-synthetic"}\n\xff\n',a=None):
    c=source(raw);a=a if a is not None else a_input()
    return {"contract":wrap("Record contract & <X>","accepted_jsonl_records",c,contract.audit(c),utf8_canon),
            "dossier":wrap("Coverage companion","separate_coverage_and_compatibility",a,dossier.report(a),ascii_canon)}
def cli(q,raw=False,cwd=None):
    return subprocess.run([sys.executable,"-B","-m","portable_lattice.l19.contract-dossier.companion"],
                          input=q if raw else json.dumps(q).encode(),capture_output=True,cwd=cwd)
class TableParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True);self.tables=[];self.tags=[];self.current=None;self.capture=None;self.buf=""
    def handle_starttag(self,tag,attrs):
        self.tags.append((tag,dict(attrs)))
        if tag=="table":self.current={"caption":None,"rows":[],"scopes":[]}
        elif tag=="tr":self.row=[]
        elif tag in ("td","th","caption"):
            self.capture=tag;self.buf=""
            if tag=="th":self.current["scopes"].append(dict(attrs).get("scope"))
    def handle_data(self,data):
        if self.capture:self.buf+=data
    def handle_endtag(self,tag):
        if self.capture==tag:
            if tag=="caption":self.current["caption"]=self.buf
            else:self.row.append(self.buf)
            self.capture=None
        elif tag=="tr":self.current["rows"].append(self.row)
        elif tag=="table":self.tables.append(self.current);self.current=None

class CompanionTests(unittest.TestCase):
    def test_exact_recomputed_source_receipts_and_semantics(self):
        q=fixture();r=comp.report(q);m=r["machine"]
        c=m["sections"]["contract"]["summary"]
        self.assertEqual(c["counts"],{"lines":3,"accepted_rows":2,"rejected_lines":1,"valid_accepted_rows":1,"invalid_accepted_rows":1,"violations":1})
        self.assertFalse(c["accepted_rows_conform"]);self.assertFalse(c["supplied_source_conforms"])
        old=dossier.report(q["dossier"]["request"])
        for k in ("grid","interval","frontier"):
            self.assertEqual(m["sections"][k],old["machine"][k])
        self.assertEqual(m["upstream"]["dossier"]["receipt_sha256"],q["dossier"]["receipt_sha256"])
        self.assertEqual(m["upstream"]["contract"]["receipt_sha256"],q["contract"]["receipt_sha256"])
        self.assertFalse(m["combined_score_available"]);self.assertFalse(m["source_truth_verified"])
        self.assertEqual(r["machine_sha256"],h(ascii_canon(m)))
        for k in ("html","text"):self.assertEqual(r[k+"_sha256"],h(r[k].encode()))

    def test_unknown_zero_quarantine_and_accepted_rows(self):
        for raw,expected,status in [(b"",None,"no_supplied_lines"),(b"\xff\n",None,"quarantined_only_no_accepted_rows"),(b'{"a <script>":1}\n',True,"accepted_rows_conform"),(b'{}\n',False,"accepted_contract_violations")]:
            r=comp.report(fixture(raw))["machine"]["sections"]["contract"]
            self.assertEqual(r["summary"]["accepted_rows_conform"],expected)
            self.assertEqual(r["status"],status)
        a=a_input()
        a["grid"]=a_section("Not supplied","utc_grid_points",None,None)
        iv={"window":[0,0],"intervals":[]}
        a["interval"]=a_section("Zero","caller_integer_duration_units",iv,dossier.analyze(**iv))
        r=comp.report(fixture(a=a))["machine"]["sections"]
        self.assertIsNone(r["grid"]["summary"])
        self.assertEqual(r["interval"]["summary"]["window"],0)
        self.assertIsNone(r["interval"]["summary"]["covered_fraction"])

    def test_accessible_semantic_tables_and_no_source_value(self):
        r=comp.report(fixture());p=TableParser();p.feed(r["html"]);p.close()
        model=[t for k in ("contract","grid","interval","frontier") for t in r["machine"]["sections"][k]["tables"]]
        self.assertEqual(len(p.tables),len(model))
        for actual,expected in zip(p.tables,model):
            self.assertEqual(actual["caption"],expected["caption"])
            self.assertEqual(actual["rows"],[expected["headers"]]+expected["rows"])
            self.assertEqual(actual["scopes"],["col"]*len(expected["headers"])+["row"]*len(expected["rows"]))
            self.assertIn(expected["caption"],r["text"])
            for row in [expected["headers"]]+expected["rows"]:self.assertIn("\t".join(row),r["text"])
        allowed={"html","head","meta","title","style","body","main","h1","p","section","h2","table","caption","thead","tbody","tr","th","td"}
        self.assertTrue(all(tag in allowed for tag,_ in p.tags))
        self.assertFalse(any(k.startswith("on") or k in ("href","src","action") for _,attrs in p.tags for k in attrs))
        self.assertNotIn("<script>",r["html"])
        self.assertIn("&lt;script&gt;",r["html"])
        self.assertNotIn("private-synthetic",json.dumps(r))
        self.assertNotIn("source_base64",json.dumps(r))

    def test_seeded_independent_row_conservation(self):
        rng=random.Random(19133);a=a_input()
        choices=[({"a <script>":1},"valid"),({"a <script>":1.0},"invalid"),
                 ({"a <script>":True},"invalid"),({"a <script>":None},"invalid"),
                 ({},"invalid"),({"a <script>":1,"other":None},"invalid"),(None,"quarantine")]
        for _ in range(40):
            selected=[rng.choice(choices) for _ in range(rng.randrange(12))]
            raw=b"".join((json.dumps(v).encode()+b"\n") if v is not None else b"\xff\n" for v,_ in selected)
            m=comp.report(fixture(raw,a=a))["machine"]["sections"]["contract"]["summary"]
            self.assertEqual(m["counts"]["lines"],len(selected))
            self.assertEqual(m["counts"]["valid_accepted_rows"],sum(k=="valid" for _,k in selected))
            self.assertEqual(m["counts"]["invalid_accepted_rows"],sum(k=="invalid" for _,k in selected))
            self.assertEqual(m["counts"]["rejected_lines"],sum(k=="quarantine" for _,k in selected))

    def test_tamper_dimension_missing_and_nested_digest_refusal(self):
        def bind(s):s["source_binding_sha256"]=h(ascii_canon({k:s[k] for k in ("source_id","dimension","request")}))
        def dim(q):q["contract"]["dimension"]="utc_grid_points";bind(q["contract"])
        def missing(q):q["contract"]["request"]=None;bind(q["contract"]);q["contract"]["request_sha256"]=h(utf8_canon(None))
        def nested(q):q["dossier"]["request"]["grid"]["receipt_sha256"]="0"*64;bind(q["dossier"]);q["dossier"]["request_sha256"]=h(ascii_canon(q["dossier"]["request"]))
        def raw_digest(q):q["contract"]["request"]["source_sha256"]="0"*64;bind(q["contract"]);q["contract"]["request_sha256"]=h(utf8_canon(q["contract"]["request"]))
        def duplicate(q):q["dossier"]["source_id"]=q["contract"]["source_id"];bind(q["dossier"])
        def cross_role(q):q["contract"]["source_id"]=q["dossier"]["request"]["grid"]["source_id"];bind(q["contract"])
        for mutate in (dim,missing,nested,raw_digest,duplicate,cross_role,
                       lambda q:q.pop("contract"),lambda q:q["contract"].update(receipt_sha256="0"*64),
                       lambda q:q["dossier"].update(request_sha256="0"*64),
                       lambda q:q["contract"].update(source_binding_sha256="0"*64),
                       lambda q:q["dossier"].update(source_id="bad\u202e text"),
                       lambda q:q["contract"].update(extra="x")):
            q=fixture();mutate(q);p=cli(q)
            self.assertEqual(p.returncode,2,p.stdout[:1000]);self.assertEqual(p.stdout,b"")
            self.assertEqual(set(json.loads(p.stderr)),{"error"})

    def test_actual_fixed_producer_cli_and_companion(self):
        q=fixture()
        for role,cmd,canonical in [
            ("contract",[sys.executable,"-I","-B","portable_lattice/l13/contract-check/contract_check.py"],utf8_canon),
            ("dossier",[sys.executable,"-B","-m","portable_lattice.l19.exception-dossier.dossier"],ascii_canon)]:
            p=subprocess.run(cmd,input=json.dumps(q[role]["request"]).encode(),capture_output=True)
            self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(h(canonical(json.loads(p.stdout))),q[role]["receipt_sha256"])
        p=cli(q);self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout),comp.report(q))
        wire=json.dumps(q).encode();padded=cli(wire+b" "*(comp.MAX_INPUT_BYTES-len(wire)),raw=True)
        self.assertEqual(padded.returncode,0,padded.stderr);self.assertEqual(padded.stdout,p.stdout)
        with patch.object(comp,"MAX_OUTPUT_BYTES",32):
            with self.assertRaises(comp.Refused):comp.report(q)
        for raw in (b'{"contract":null,"contract":null}',b'\xff',b'{"x":NaN}',b'{"x":1.0}',b" "*(comp.MAX_INPUT_BYTES+1)):
            p=cli(raw,raw=True);self.assertEqual(p.returncode,2);self.assertEqual(p.stdout,b"")

    def test_preflight_entire_reviewed_closure(self):
        base=Path(comp.__file__).resolve().parents[3];wire=fixture()
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp);own=target/"portable_lattice/l19/contract-dossier";own.mkdir(parents=True)
            (own/"companion.py").write_bytes(Path(comp.__file__).read_bytes())
            for path,size,digest in comp.SOURCE_PINS:
                p=target/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((base/path).read_bytes())
            # Alter the LAST reviewed source so preflight must reject before ANY activation.
            path=comp.SOURCE_PINS[-1][0];p=target/path;src=p.read_bytes()
            first,rest=src.split(b"\n",1);marker=b'print("UNREVIEWED_MARKER")'
            same=marker+b" "*(len(first)-len(marker))+b"\n"+rest
            self.assertEqual(len(same),len(src))
            for data in (same,src+b'\nprint("UNREVIEWED_MARKER")\n',None):
                if data is None:p.unlink()
                else:p.write_bytes(data)
                out=cli(wire,cwd=tmp);self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,b"")
                self.assertEqual(json.loads(out.stderr),{"error":"pinned_dependency_mismatch"})
            p.write_bytes(src);out=cli(wire,cwd=tmp);self.assertEqual(out.returncode,0,out.stderr)

if __name__=="__main__":unittest.main()
