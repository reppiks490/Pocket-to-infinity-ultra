import json,pathlib,subprocess,sys,unittest,tempfile,shutil
HERE=pathlib.Path(__file__).resolve().parent
def ref(target):return {"type":"reference","label":"fictional reference","target":target}
def sec(i,title=None,lev=1,blocks=None):return {"id":i,"title":title or i,"level":lev,"blocks":blocks or []}
def manual(sections):return {"title":"Synthetic manual","sections":sections}
def call(before,after):
 return raw(json.dumps({"before":before,"after":after}).encode())
def raw(data):
 p=subprocess.run([sys.executable,"-I","-B",str(HERE/"navigation_audit.py")],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5)
 return p.returncode,json.loads(p.stdout)
def compiler(req):
 p=subprocess.run([sys.executable,"-I","-B",str(HERE/"manual_pinned.py")],input=json.dumps(req).encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5)
 assert p.returncode==0,p.stderr
 return json.loads(p.stdout)
def example():
 before=manual([sec("a","First",blocks=[ref("old"),ref("old"),ref("future"),ref("missing"),ref("x")]),
                sec("x","Original X",2),sec("old",blocks=[ref("missing")]),sec("b"),sec("y")])
 after=manual([sec("a","First",blocks=[{"type":"paragraph","text":"fiction"},ref("old"),ref("future"),ref("old"),ref("old"),ref("missing"),ref("x"),ref("new-missing")]),
               sec("b"),sec("x","Renamed X",2),sec("y",lev=2),sec("future")])
 return before,after
class Tests(unittest.TestCase):
 def test_navigation_changes(self):
  a,b=example();code,r=call(a,b);self.assertEqual(code,0)
  s=r["sections"]
  self.assertEqual(s["added_ids"],["future"]);self.assertEqual(s["removed_ids"],["old"])
  self.assertEqual(s["renamed_ids"],["x"]);self.assertEqual(s["reparented_ids"],["x","y"])
  self.assertEqual(s["level_changed_ids"],["y"])
  self.assertEqual(s["preserved_anchors"],["s-a","s-b","s-x","s-y"])
  self.assertEqual(s["anchor_changes"],[])
 def test_reference_transitions_and_multiplicity(self):
  a,b=example();_,r=call(a,b)
  k=r["reference_counts"]
  self.assertEqual(k,{"newly_broken":2,"newly_resolved":1,"known_broken":1,"unchanged_resolved":1,
   "added_broken":2,"added_resolved":0,"removed_broken":1,"removed_resolved":0})
  same=[x for x in r["reference_groups"] if x["source"]=="a" and x["target"]=="old"][0]
  self.assertEqual(same["before_block_indexes"],[0,1]);self.assertEqual(same["after_block_indexes"],[1,3,4])
  self.assertEqual(same["counts"]["newly_broken"],2);self.assertEqual(same["counts"]["added_broken"],1)
 def test_actual_compiler_oracle(self):
  a,b=example();before,after=compiler(a),compiler(b);_,r=call(a,b)
  self.assertEqual(r["compiler_counts"],{"before":before["counts"],"after":after["counts"]})
  self.assertEqual(r["compiler_navigation_verified"],{"before":True,"after":True})
  bo={x["id"]:x for x in before["outline"]};ao={x["id"]:x for x in after["outline"]}
  self.assertEqual(r["sections"]["preserved_anchors"],sorted(bo[x]["anchor"] for x in bo.keys()&ao.keys()))
  self.assertEqual(r["sections"]["reparented_ids"],sorted(x for x in bo.keys()&ao.keys() if bo[x]["parent"]!=ao[x]["parent"]))
 def test_index_shift_not_new_broken(self):
  a=manual([sec("a",blocks=[ref("missing"),ref("b")]),sec("b")])
  b=manual([sec("a",blocks=[{"type":"paragraph","text":"inserted"},ref("b"),ref("missing")]),sec("b")])
  _,r=call(a,b);self.assertEqual(r["reference_counts"]["known_broken"],1);self.assertEqual(r["reference_counts"]["unchanged_resolved"],1)
  self.assertEqual(r["reference_counts"]["newly_broken"],0)
 def test_id_rename_not_inferred(self):
  a=manual([sec("a","Same title")]);b=manual([sec("b","Same title")])
  _,r=call(a,b);self.assertEqual(r["sections"]["renamed_ids"],[])
  self.assertEqual(r["sections"]["added_ids"],["b"]);self.assertEqual(r["sections"]["removed_ids"],["a"])
 def test_added_and_removed_resolved(self):
  a=manual([sec("a",blocks=[ref("a")]),sec("b")]);b=manual([sec("a",blocks=[ref("b")]),sec("b")])
  _,r=call(a,b);self.assertEqual(r["reference_counts"]["added_resolved"],1);self.assertEqual(r["reference_counts"]["removed_resolved"],1)
 def test_pin_missing_or_modified(self):
  with tempfile.TemporaryDirectory() as d:
   tmp=pathlib.Path(d)
   shutil.copyfile(HERE/"navigation_audit.py",tmp/"navigation_audit.py")
   data=json.dumps({"before":manual([sec("a")]),"after":manual([sec("a")])}).encode()
   for altered in (False,True):
    if altered:
     (tmp/"manual_pinned.py").write_text("# inert modified source, not the pin")
    p=subprocess.run([sys.executable,"-I","-B",str(tmp/"navigation_audit.py")],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5)
    self.assertEqual((p.returncode,json.loads(p.stdout)),(2,{"error":"compiler_pin"}))
 def test_literal_markup_not_navigation(self):
  a=manual([sec("a","Fake <a href='https://invalid.test'> link",blocks=[{"type":"paragraph","text":"<h2 id='fake'>literal</h2>"},ref("b")]),sec("b")])
  b=manual([sec("a","Renamed & text",blocks=[ref("b")]),sec("b")])
  c,r=call(a,b);self.assertEqual(c,0)
  self.assertEqual(r["sections"]["renamed_ids"],["a"])
  self.assertEqual(r["reference_counts"]["unchanged_resolved"],1)
  self.assertEqual(r["compiler_navigation_verified"],{"before":True,"after":True})
 def test_counts_conserve_multiplicity(self):
  a,b=example();_,r=call(a,b);k=r["reference_counts"]
  old=sum(r["compiler_counts"]["before"][x] for x in ("resolved","broken"))
  new=sum(r["compiler_counts"]["after"][x] for x in ("resolved","broken"))
  matched=sum(k[x] for x in ("newly_broken","newly_resolved","known_broken","unchanged_resolved"))
  self.assertEqual(old,matched+k["removed_broken"]+k["removed_resolved"])
  self.assertEqual(new,matched+k["added_broken"]+k["added_resolved"])
 def test_sample_replay(self):
  code,r=raw((HERE/"synthetic_versions.json").read_bytes())
  self.assertEqual(code,0);self.assertEqual(r,json.loads((HERE/"expected_navigation.json").read_text()))
 def test_refusals(self):
  good=manual([sec("a")]);bad=[manual([sec("a"),sec("a")]),manual([sec("a",lev=2)]),manual([sec("a"),sec("b",lev=3)]),
    manual([sec("a",blocks=[ref("https://invalid.test")])]),manual([sec("a",blocks=[{"type":"html","text":"<b>x</b>"}])]),manual([sec("a",lev=True)]),
    {"title":"manual","sections":[]},manual([sec("a",blocks=[ref("b")]*21)])]
  for b in bad:
   with self.subTest(b=b):self.assertEqual(call(good,b),(2,{"error":"invalid_request","side":"after"}))
  for data in [b'{',b'null',b'{"before":{},"before":{},"after":{}}',b'\xff',b' '*524289]:
   self.assertEqual(raw(data)[0],2)
if __name__=="__main__":unittest.main()
