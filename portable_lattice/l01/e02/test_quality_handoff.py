import hashlib
import json
import re
import subprocess
import sys
import unittest
from html.parser import HTMLParser
from unittest.mock import patch

from portable_lattice.l01.e02.quality_handoff import run, stable, verify_source_pins, MAX_BYTES, SOURCE_PINS
from portable_lattice.l01.schema_drift import compare
from portable_lattice.l06.missingness import report as missingness_report
from portable_lattice.l13.dictionary_renderer import render
from portable_lattice.l14.inert_table import encode,decode
from portable_lattice.l16.quarantine import quarantine

FORMULA="=SUM(1,2)"
MARKUP="<script>alert(1)</script>"
FIELDS=[{"name":FORMULA,"type":"number","description":"Declared & <review>","required":True},
        {"name":MARKUP,"type":"text","description":"Literal <b>field</b>","required":False},
        {"name":"never_seen","type":"boolean","description":"Not observed yet","required":True}]

def raw_request(before,after,fields=FIELDS):
    return stable({"before_jsonl":before,"after_jsonl":after,"fields":fields})

def data():
    before=json.dumps({FORMULA:1,MARKUP:None})+"\n"
    after="\n".join([json.dumps({FORMULA:0,MARKUP:""}),json.dumps({FORMULA:None,"other":"PRIVATE_VALUE"}),
                    json.dumps({MARKUP:False}), '{"x":1,"x":2}', '{"nested":[]}', ""])
    return before,after

def sha(b):
    return hashlib.sha256(b).hexdigest()

class Markup(HTMLParser):
    def __init__(self):
        super().__init__();self.tags=[];self.parts=[]
    def handle_starttag(self,tag,attrs): self.tags.append(tag)
    def handle_data(self,data): self.parts.append(data)

class HandoffTests(unittest.TestCase):
    def test_pipeline_partial_counts_and_no_value_echo(self):
        before,after=data();r=run(raw_request(before,after))
        flags=r["coverage"]
        self.assertTrue(flags["partial_source_rows"])
        self.assertFalse(flags["no_accepted_rows"])
        self.assertFalse(r["external_completeness_verified"])
        q=r["stages"]["quarantine_after"]["result"]
        self.assertEqual(q["counts"],{"lines":5,"accepted":3,"rejected":2})
        self.assertTrue(all(set(x)=={"line","sha256"} for x in q["accepted_line_hashes"]))
        self.assertNotIn("PRIVATE_VALUE",json.dumps(r))
        cols={c["column"]:c for c in r["stages"]["missingness"]["result"]["column_counts"]}
        self.assertEqual((cols[FORMULA]["absent"],cols[FORMULA]["null"],cols[FORMULA]["observed"]),(1,1,1))
        self.assertEqual((cols[MARKUP]["absent"],cols[MARKUP]["null"],cols[MARKUP]["observed"]),(1,0,2))
        self.assertEqual(cols["never_seen"]["absent"],3)
        self.assertFalse(r["declared_type_validity_verified"])

    def test_stage_hashes_actual_full_outputs(self):
        before,after=data();raw=raw_request(before,after);r=run(raw);s=r["stages"]
        qb,qa=quarantine(before.encode()),quarantine(after.encode())
        b=[x["record"] for x in qb["accepted"]];a=[x["record"] for x in qa["accepted"]]
        m=missingness_report(a,[f["name"] for f in FIELDS])
        d=render(FIELDS,m["column_counts"])
        table=s["inert_decode"]["result"]
        stages={
          "quarantine_before":(before.encode(),qb),"quarantine_after":(after.encode(),qa),
          "schema_drift":(stable({"before":b,"after":a}),compare(b,a)),
          "missingness":(stable({"rows":a,"columns":[f["name"] for f in FIELDS]}),m),
          "dictionary":(stable({"fields":FIELDS,"column_counts":m["column_counts"]}),d),
          "inert_encode":(stable(table),encode(table)),
          "inert_decode":(stable(s["inert_encode"]["result"]),decode(**s["inert_encode"]["result"]))}
        self.assertEqual(r["envelope_sha256"],sha(raw))
        self.assertEqual(set(s),set(stages))
        for name,(inp,out) in stages.items():
            self.assertEqual(s[name]["input_sha256"],sha(inp),name)
            self.assertEqual(s[name]["output_sha256"],sha(stable(out)),name)
            self.assertEqual(s[name]["result_sha256"],sha(stable(s[name]["result"])),name)
        self.assertFalse(s["quarantine_after"]["output_disclosed"])
        self.assertTrue(s["dictionary"]["output_disclosed"])

    def test_html_safe_and_inert_table_exact(self):
        before,after=data();r=run(raw_request(before,after));s=r["stages"]
        d=s["dictionary"]["result"];p=Markup();p.feed(d["html"])
        self.assertNotIn("script",p.tags)
        self.assertIn(MARKUP,p.parts)
        self.assertIn(FORMULA,p.parts)
        self.assertEqual(sha(d["html"].encode()),d["html_sha256"])
        self.assertEqual(sha(d["text"].encode()),d["text_sha256"])
        enc=s["inert_encode"]["result"]
        self.assertNotIn(FORMULA,enc["transport"]);self.assertNotIn(MARKUP,enc["transport"])
        for line in enc["transport"].splitlines():
            self.assertTrue(all(re.fullmatch(r"L14_[A-Za-z0-9_-]+",t) for t in line.split(",")))
        table=decode(**enc)
        self.assertEqual(stable(table),stable(s["inert_decode"]["result"]))
        self.assertEqual(table["rows"][0][0],FORMULA)
        self.assertTrue(r["verification"]["inert_roundtrip_exact"])

    def test_empty_and_all_rejected_separate(self):
        r=run(raw_request("",""));f=r["coverage"]
        self.assertTrue(f["no_accepted_rows"]);self.assertFalse(f["partial_source_rows"])
        for row in r["stages"]["dictionary"]["result"]["rows"]:
            self.assertIsNone(row["observed_required"]);self.assertIsNone(row["observed_nonnull"])
        r=run(raw_request("not json","{}\ninvalid"))
        self.assertTrue(r["coverage"]["partial_source_rows"])
        self.assertTrue(r["coverage"]["no_before_rows"])
        self.assertFalse(r["coverage"]["no_after_rows"])
        r=run(raw_request("bad","bad"))
        self.assertTrue(r["coverage"]["partial_source_rows"])
        self.assertTrue(r["coverage"]["no_accepted_rows"])

    def test_requiredness_is_observation_not_contract_validation(self):
        r=run(raw_request("",json.dumps({FORMULA:None})+"\n"))
        d={x["name"]:x for x in r["stages"]["dictionary"]["result"]["rows"]}
        self.assertTrue(d[FORMULA]["contract_required"])
        self.assertTrue(d[FORMULA]["observed_required"])
        self.assertFalse(d[FORMULA]["observed_nonnull"])
        self.assertFalse(d["never_seen"]["observed_required"])
        self.assertFalse(r["declared_type_validity_verified"])

    def test_invalid_contract_or_envelope_refused(self):
        good={**FIELDS[0]}
        cases=[[],[good,good],[dict(good,required=1)],[dict(good,name="")],[dict(good,description="bad\nline")],
               [dict(good,extra="x")],[{"name":"x"}],[dict(good,name=3)], [dict(good,name=str(i)) for i in range(33)]]
        for fields in cases:
            with self.subTest(fields=str(fields)[:80]),self.assertRaises(ValueError):run(raw_request("","",fields))
        for raw in (b'{"before_jsonl":"","before_jsonl":"","after_jsonl":"","fields":[]}',
                    b'{"before_jsonl":1,"after_jsonl":"","fields":[]}',b'{"before_jsonl":"","after_jsonl":"","fields":[],"extra":true}',
                    b'{"before_jsonl":"","after_jsonl":"","fields":[NaN]}',b'{',b'\xff',b' '*(MAX_BYTES+1)):
            with self.subTest(prefix=raw[:60]),self.assertRaises(ValueError):run(raw)

    def test_rejected_l01_input_fails_closed(self):
        # L16 deliberately accepts larger integers than the exact portable L01 limit.
        with self.assertRaises(ValueError):run(raw_request('{"x":9007199254740992}',""))
        with self.assertRaises(ValueError):run(raw_request("{}", "{}\n"*1001))

    def test_pins_verified_and_mismatch_refusal(self):
        self.assertEqual(verify_source_pins(),SOURCE_PINS)
        path=next(iter(SOURCE_PINS))
        with patch.dict(SOURCE_PINS,{path:"0"*64}):
            with self.assertRaises(RuntimeError):run(raw_request("",""))

    def test_downstream_invariant_mismatch_refused(self):
        def bad_missing(rows,columns):
            out=missingness_report(rows,columns)
            out["column_counts"][0]["absent"]+=1
            return out
        with patch("portable_lattice.l06.missingness.report",side_effect=bad_missing):
            with self.assertRaises(RuntimeError):run(raw_request("",""))
        def bad_encode(table):
            out=encode(table)
            out["transport"]="L14_bad"+out["transport"]
            return out
        with patch("portable_lattice.l14.inert_table.encode",side_effect=bad_encode):
            with self.assertRaises(ValueError):run(raw_request("",""))

    def test_maximum_contract_columns(self):
        fields=[{"name":f"field{i}","type":"text","description":"Synthetic","required":False} for i in range(32)]
        r=run(raw_request("","",fields))
        self.assertEqual(len(r["stages"]["missingness"]["result"]["pairs"]),496)
        self.assertEqual(len(r["stages"]["inert_decode"]["result"]["rows"]),32)
        self.assertTrue(r["verification"]["inert_roundtrip_exact"])

    def test_actual_cli_success_determinism_and_static_refusal(self):
        before,after=data();raw=raw_request(before,after)
        cmd=[sys.executable,"-B","-m","portable_lattice.l01.e02.quality_handoff"]
        p=subprocess.run(cmd,input=raw,capture_output=True,timeout=20,check=True)
        self.assertEqual(p.stdout,stable(run(raw))+b"\n")
        self.assertEqual(p.stderr,b"")
        q=subprocess.run(cmd,input=raw_request("","",[dict(FIELDS[0],required="PRIVATE")]),capture_output=True,timeout=20)
        self.assertEqual((q.returncode,q.stdout),(2,b""));self.assertNotIn(b"PRIVATE",q.stderr)
        self.assertEqual(run(raw),run(raw))

if __name__=="__main__":
    unittest.main()
