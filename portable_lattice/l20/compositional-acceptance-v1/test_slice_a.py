import base64,copy,hashlib,json,pathlib,subprocess,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent
CLI=HERE/"slice_a.py"
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode()
def frame(*docs):return "".join(json.dumps({"document_json":json.dumps(d,ensure_ascii=True,separators=(",",":"))},ensure_ascii=True)+"\n" for d in docs)
def field(name,path):return {"name":name,"path":path,"type":"scalar","description":"Synthetic declared field","required":False}
def req():
 return {"before_jsonl":frame({"x":{"a":1},"x.a":True,"arr":[-0.0,None]},{"x":{"a":1},"x.a":True,"arr":[-0.0,None]}),"after_jsonl":frame({"x":{"a":1.0},"x.a":False,"arr":[0.0,None]},{"x.a":None,"arr":[3]}),"fields":[field("nested",[{"key":"x"},{"key":"a"}]),field("literal",[{"key":"x.a"}]),field("first",[{"key":"arr"},{"index":0}]),field("second",[{"key":"arr"},{"index":1}])]}
def call(q):return subprocess.run([sys.executable,"-I","-B",str(CLI)],input=canon(q),capture_output=True,timeout=20)
class SliceA(unittest.TestCase):
 def test_full_composition(self):
  p=call(req());self.assertEqual(p.returncode,0,p.stderr);r=json.loads(p.stdout)
  self.assertEqual(r["coverage"]["executed_families"],["L16","L15","L01","L06","L13","L14"]);self.assertEqual(r["coverage"]["executed_count"],6)
  self.assertEqual(r["stages"]["shape"]["result"]["documents_after"],2)
  self.assertEqual(r["stages"]["schema"]["result"]["rows_after"],2)
  c={x["column"]:x for x in r["stages"]["missingness"]["result"]["column_counts"]}
  self.assertEqual((c["nested"]["absent"],c["literal"]["null"],c["second"]["absent"]),(1,1,1))
  self.assertTrue(r["verification"]["projection_exact_roundtrip"]);self.assertTrue(r["verification"]["inert_roundtrip_exact"])
  self.assertNotEqual(r["stages"]["project_before"]["output_sha256"],r["stages"]["project_after"]["output_sha256"])
  self.assertEqual(r["stages"]["inert_before"]["result"]["manifest"]["rows"],2)
  self.assertEqual(r["stages"]["inert_after"]["result"]["manifest"]["rows"],2)
 def test_transport_independent_tokens(self):
  p=call(req());self.assertEqual(p.returncode,0,p.stderr);r=json.loads(p.stdout)
  for side,expected in [("before",[[True,1,True,True,True,-0.0,True,None]]*2),("after",[[True,1.0,True,False,True,0.0,True,None],[False,None,True,None,True,3,False,None]])]:
   encoded=r["stages"]["inert_"+side]["result"];lines=encoded["transport"].splitlines()
   self.assertTrue(all(t.startswith("L14_") for line in lines for t in line.split(",")))
   cells=[[json.loads(base64.urlsafe_b64decode(t[4:]+"="*(-len(t[4:])%4))) for t in line.split(",")] for line in lines]
   headers=[tag+n for n in ("nested","literal","first","second") for tag in ("present:","value:")]
   self.assertEqual(canon(cells[0]),canon(headers))
   self.assertEqual(canon(cells[1:]),canon(expected))
   self.assertEqual(hashlib.sha256(canon({"headers":headers,"rows":expected})).hexdigest(),encoded["manifest"]["table_sha256"])
 def test_mixed_container_mapping(self):
  q=req();q["fields"].append(field("bad",[{"key":"arr"},{"key":"0"}]))
  p=call(q);self.assertEqual(p.returncode,2);self.assertIn(b"PROJECTION_COLLISION",p.stderr);self.assertFalse(p.stdout)
 def test_no_loss(self):
  for doc in [{"x":{"a":1,"b":2}},{"x":{}},{"arr":[]},{"arr":[1,2,3]}]:
   q=req();q["after_jsonl"]=frame(doc);p=call(q);self.assertEqual(p.returncode,2);self.assertFalse(p.stdout);self.assertIn(b"PROJECTION",p.stderr)
 def test_duplicate_and_prefix_map(self):
  for f in [field("other",[{"key":"x"},{"key":"a"}]),field("nested",[{"key":"unrelated"}]),field("prefix",[{"key":"x"}])]:
   q=req();q["fields"].append(f);p=call(q);self.assertEqual(p.returncode,2);self.assertFalse(p.stdout)
 def test_quarantine_and_strict_inner(self):
  q=req();q["after_jsonl"]='{"x":{"a":1}}\n';p=call(q);self.assertEqual(p.returncode,2);self.assertIn(b"QUARANTINE",p.stderr);self.assertFalse(p.stdout)
  q=req();q["after_jsonl"]=json.dumps({"document_json":'{"x":1,"x":2}'})+"\n";p=call(q);self.assertEqual(p.returncode,2);self.assertFalse(p.stdout)
 def test_absent_null_and_typed_array(self):
  q=req();q["after_jsonl"]=frame({},{"x":{"a":None}},{"arr":[1]});p=call(q);self.assertEqual(p.returncode,0,p.stderr)
  r=json.loads(p.stdout);c={x["column"]:x for x in r["stages"]["missingness"]["result"]["column_counts"]}
  self.assertEqual((c["nested"]["absent"],c["nested"]["null"],c["nested"]["observed"]),(2,1,0))
 def test_empty_after(self):
  q=req();q["after_jsonl"]="";p=call(q);self.assertEqual(p.returncode,0,p.stderr);r=json.loads(p.stdout)
  self.assertTrue(r["coverage"]["empty_after"]);self.assertEqual(r["stages"]["inert_after"]["result"]["manifest"]["rows"],0)
 def test_transport_narrower_bound(self):
  q=req();q["after_jsonl"]=frame({"x":{"a":"z"*2049}})
  p=call(q);self.assertEqual(p.returncode,2);self.assertFalse(p.stdout);self.assertIn(b"TRANSPORT_DOMAIN_REFUSAL",p.stderr)
 def test_source_tamper(self):
  import tempfile,shutil
  root=HERE.parents[2]
  with tempfile.TemporaryDirectory() as td:
   copied=pathlib.Path(td)/"pack";shutil.copytree(root/"portable_lattice",copied/"portable_lattice")
   target=copied/"portable_lattice/l15/nested_shape.py";target.write_bytes(target.read_bytes()+b"\n")
   cli=copied/"portable_lattice/l20/compositional-acceptance-v1/slice_a.py"
   p=subprocess.run([sys.executable,"-I","-B",str(cli)],input=canon(req()),capture_output=True,timeout=20)
   self.assertNotEqual(p.returncode,0);self.assertFalse(p.stdout);self.assertIn(b"INTEGRITY",p.stderr)
if __name__=="__main__":unittest.main()
