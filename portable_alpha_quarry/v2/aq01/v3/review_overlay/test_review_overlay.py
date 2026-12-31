"""AQ01 V3-B exact review overlay tests."""
import copy,hashlib,json,pathlib,subprocess,sys,unittest
def cli(q):return execute(json.dumps(q,ensure_ascii=True).encode())
def execute(raw):
 p=subprocess.run([sys.executable,"-B",str(pathlib.Path(__file__).with_name("review_overlay.py"))],input=raw,capture_output=True)
 return p.returncode,json.loads(p.stdout)
def sha(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
def ident(v):return {"scheme":"doi" if v.lower().startswith("10.") else "local","value":v}
def rec(v,title):return {"identity":ident(v),"title":title,"source":{"locator":None,"observed_at":None},"rights":{"status":"unknown","statement":None}}
def claim(i,rs):return {"id":i,"statement":"Synthetic claim","references":[ident(v) for v in rs]}
def fixture():
 before={"records":[rec("10.1234/A","first"),rec("10.1234/a","second"),rec("x","x"),rec("twin","same"),rec("twin","same")],"claims":[claim("C",["10.1234/a","10.1234/A","missing","twin","x"]),claim("D",["10.1234/a"])]}
 after=copy.deepcopy(before);after["records"][1]["title"]="second revised";after["claims"]=[claim("C",["10.1234/a","missing"]),claim("D",["10.1234/a"])]
 return {"before":before,"after":after,"reviews":[]}
def preference(q,side="before",claim_id="C",ref="10.1234/a",idx=1):
 r=copy.deepcopy(q[side]["records"][idx])
 if r["identity"]["scheme"]=="doi":r["identity"]["value"]=r["identity"]["value"].lower()
 return {"edition":side,"edition_sha256":sha(q[side]),"claim_id":claim_id,"identity":ident(ref),"disposition":"prefer_candidate","candidate_index":idx,"record_sha256":sha(r),"rationale":"Caller considers this declaration a candidate, not proof."}
def note(q,ref="missing",action="withhold_review"):
 return {"edition":"before","edition_sha256":sha(q["before"]),"claim_id":"C","identity":ident(ref),"disposition":action,"candidate_index":None,"record_sha256":None,"rationale":"No review conclusion yet."}
class Tests(unittest.TestCase):
 def result(self,q):
  c,o=cli(q);self.assertEqual(c,0);return o
 def test_preference_no_resolution(self):
  q=fixture();base=self.result(q);q["reviews"]=[preference(q)]
  o=self.result(q);self.assertEqual(o["baseline"],base["baseline"])
  r=o["overlays"][0];self.assertEqual(r["original_status"],"ambiguous");self.assertEqual(r["structural_status_after"],"ambiguous")
  self.assertEqual(r["preference_record"]["index"],1);self.assertEqual(r["reference_indices"],[0,1])
  self.assertIn("unknown_rights",r["preference_record"]["flags"]);self.assertEqual(r["unselected_candidate_indices"],[0])
  self.assertEqual(o["coverage"]["reviewed_reference_groups"],1);self.assertGreater(o["coverage"]["unreviewed_reference_groups"],0)
  self.assertEqual(o["coverage"]["unresolved_structural_groups"],base["coverage"]["unresolved_structural_groups"])
 def test_notes(self):
  q=fixture();q["reviews"]=[note(q),note(q,"twin","defer")]
  o=self.result(q);r={x["identity"]["value"]:x for x in o["overlays"]}
  self.assertEqual(r["missing"]["structural_status_after"],"missing");self.assertEqual(r["missing"]["disposition"],"withhold_review")
  self.assertIsNone(r["missing"]["preference_record"]);self.assertEqual(r["twin"]["structural_status_after"],"ambiguous")
 def test_scope_and_stale(self):
  q=fixture();d=preference(q);q["after"]["records"][0]["title"]="different after"
  q["reviews"]=[d];self.result(q) # other edition does not invalidate before
  q["before"]["records"][0]["title"]="changed";self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
  q=fixture();d=preference(q);d["edition"]="after";d["edition_sha256"]=sha(q["after"]);q["reviews"]=[d]
  self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
 def test_invalid_candidates(self):
  edits=[("candidate_index",2),("record_sha256","0"*64),("candidate_index",True),("claim_id","nonexistent"),("identity",ident("missing")),("rationale",""),("edition_sha256","0"*64)]
  for k,v in edits:
   q=fixture();d=preference(q);d[k]=v;q["reviews"]=[d];self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
  for d in (lambda q:preference(q,ref="x",idx=2),lambda q:preference(q,ref="twin",idx=3),lambda q:note(q,"x","defer")):
   q=fixture();q["reviews"]=[d(q)];self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
 def test_duplicate_and_canonical(self):
  q=fixture();d=preference(q);e=copy.deepcopy(d);e["identity"]["value"]="10.1234/A";q["reviews"]=[d,e]
  self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
  q["reviews"]=[e];o=self.result(q);self.assertEqual(o["overlays"][0]["identity"],ident("10.1234/a"))
  self.assertEqual(execute(b'{"before":{},"before":{},"after":{},"reviews":[]}'),(2,{"error":"invalid_request"}))
 def test_order_and_oracle(self):
  q=fixture();q["reviews"]=[preference(q,"after"),preference(q,"before",claim_id="D",idx=0),note(q)]
  o=self.result(q);expected={("after","C","10.1234/a"):1,("before","D","10.1234/a"):0,("before","C","missing"):None}
  self.assertEqual({(r["edition"],r["claim_id"],r["identity"]["value"]):None if r["preference_record"] is None else r["preference_record"]["index"] for r in o["overlays"]},expected)
  q["reviews"].reverse();self.assertEqual(self.result(q),o)
 def test_bounds(self):
  q=fixture();d=note(q);d["rationale"]="z"*1001;q["reviews"]=[d];self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
  q["reviews"]=[note(q)]*257;self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
 def test_seeded_independent_candidate_oracle(self):
  import random
  rng=random.Random(401031)
  for round in range(20):
   q=fixture()
   # Distinct explicit declaration titles with exact identity; reorder source records.
   records=[rec("10.1234/A","value"+str(i)) for i in range(2+rng.randrange(5))]
   records += [rec("x","ordinary"),rec("other","different")]
   rng.shuffle(records)
   q["before"]={"records":records,"claims":[claim("C",["10.1234/A","10.1234/a"]),claim("D",["10.1234/a"])]}
   indices=[i for i,r in enumerate(records) if r["identity"]["scheme"]=="doi"]
   idx=rng.choice(indices);d=preference(q,idx=idx);q["reviews"]=[d]
   o=self.result(q);r=o["overlays"][0]
   # Independent direct raw declaration hashing, no reliance on baseline candidate indices.
   expected=[]
   for i in indices:
    rr=copy.deepcopy(records[i]);rr["identity"]["value"]=rr["identity"]["value"].lower();expected.append(sha(rr))
   self.assertEqual(r["original_candidate_indices"],indices)
   self.assertEqual(r["original_candidate_hashes"],sorted(expected))
   self.assertEqual(r["preference_record"]["record_sha256"],expected[indices.index(idx)])
   self.assertEqual(r["unselected_candidate_indices"],[i for i in indices if i!=idx])
   self.assertEqual(r["structural_status_after"],"ambiguous")
if __name__=="__main__":unittest.main()
