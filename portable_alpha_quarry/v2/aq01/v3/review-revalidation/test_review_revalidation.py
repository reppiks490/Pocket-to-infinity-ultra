"""AQ01 V3-C historical review revalidation tests."""
import copy,hashlib,json,pathlib,random,subprocess,sys,unittest
def execute(raw):
 p=subprocess.run([sys.executable,"-B",str(pathlib.Path(__file__).with_name("review_revalidation.py"))],input=raw,capture_output=True)
 return p.returncode,json.loads(p.stdout)
def cli(q):return execute(json.dumps(q,ensure_ascii=True).encode())
def sha(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
def ident(v):return {"scheme":"doi" if v.lower().startswith("10.") else "local","value":v}
def rec(v,title):return {"identity":ident(v),"title":title,"source":{"locator":None,"observed_at":None},"rights":{"status":"unknown","statement":None}}
def claim(i,refs,statement="Synthetic claim"):return {"id":i,"statement":statement,"references":[ident(v) for v in refs]}
def review(q,side,cid,ref,disposition,idx=None):
 raw=q["source" if side=="before" else "target"];h=None
 if idx is not None:
  r=copy.deepcopy(raw["records"][idx]);r["identity"]["value"]=r["identity"]["value"].lower() if r["identity"]["scheme"]=="doi" else r["identity"]["value"];h=sha(r)
 return {"edition":side,"edition_sha256":sha(raw),"claim_id":cid,"identity":ident(ref),"disposition":disposition,"candidate_index":idx,"record_sha256":h,"rationale":"Explicit caller review on "+side}
def fixture():
 s={"records":[rec("10.1234/A","first"),rec("10.1234/a","selected"),rec("x","x1"),rec("x","x2"),rec("z","z1"),rec("z","z2")],
    "claims":[claim("C",["10.1234/a","missing","x"]),claim("D",["z"]),claim("E",["missing"])]}
 d=copy.deepcopy(s);d["records"]=[d["records"][1],d["records"][0],rec("x","changed"),rec("x","other"),rec("z","z1")];d["claims"]=[claim("C",["10.1234/a","missing","x"],"Changed statement"),claim("D",["z"])]
 q={"source":s,"target":d,"historical_reviews":[],"fresh_reviews":[]}
 q["historical_reviews"]=[review(q,"before","C","10.1234/a","prefer_candidate",1),review(q,"before","C","x","prefer_candidate",2),review(q,"before","C","missing","withhold_review"),review(q,"before","D","z","prefer_candidate",4),review(q,"before","E","missing","defer")]
 return q
def item(o,cid,v):return next(r for r in o["revalidation"] if r["claim_id"]==cid and r["identity"]["value"]==v)
class Tests(unittest.TestCase):
 def result(self,q):
  c,o=cli(q);self.assertEqual(c,0);return o
 def test_stale_and_moved(self):
  q=fixture();o=self.result(q);r=item(o,"C","10.1234/a")
  self.assertEqual(r["status"],"eligible_fresh_preference");self.assertTrue(r["claim_statement_changed"])
  self.assertEqual(r["historical_candidate_index"],1);self.assertEqual(r["target_candidate_index"],0)
  self.assertEqual(r["target_structural_status"],"ambiguous");self.assertFalse(r["fresh_review_recorded"])
  self.assertEqual(item(o,"C","x")["status"],"candidate_absent_or_changed")
  self.assertEqual(item(o,"C","missing")["status"],"eligible_fresh_note");self.assertEqual(item(o,"D","z")["status"],"target_now_linked")
  self.assertEqual(item(o,"E","missing")["status"],"target_claim_removed");self.assertEqual(o["counts"]["automatic_transfers"],0)
 def test_explicit_fresh(self):
  q=fixture();base=self.result(q);q["fresh_reviews"]=[review(q,"after","C","10.1234/a","prefer_candidate",0),review(q,"after","C","missing","defer")]
  o=self.result(q);self.assertEqual(o["overlay"]["baseline"],base["overlay"]["baseline"])
  self.assertTrue(item(o,"C","10.1234/a")["fresh_review_recorded"]);self.assertTrue(item(o,"C","missing")["fresh_review_recorded"])
  self.assertEqual(o["counts"]["fresh_reviews_recorded"],2);self.assertEqual(o["counts"]["automatic_transfers"],0)
  self.assertEqual(item(o,"C","10.1234/a")["target_structural_status"],"ambiguous")
 def test_ambiguous_and_removed(self):
  q=fixture();q["target"]["records"].append(copy.deepcopy(q["target"]["records"][0]));q["target"]["claims"][0]["references"].remove(ident("missing"))
  o=self.result(q);self.assertEqual(item(o,"C","10.1234/a")["status"],"candidate_hash_not_unique");self.assertEqual(item(o,"C","missing")["status"],"target_reference_removed")
  q=fixture();q["target"]["records"]=[r for r in q["target"]["records"] if r["identity"]["scheme"]!="doi"];o=self.result(q);self.assertEqual(item(o,"C","10.1234/a")["status"],"target_now_missing")
 def test_refuse_bad_transfer(self):
  q=fixture()
  for cid,ref,disposition,idx in [("C","10.1234/a","prefer_candidate",1),("C","x","prefer_candidate",2),("D","z","prefer_candidate",4),("C","missing","prefer_candidate",0),("D","z","defer",None)]:
   q["fresh_reviews"]=[review(q,"after",cid,ref,disposition,idx)];self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
  q["fresh_reviews"]=[review(q,"after","C","10.1234/a","prefer_candidate",0)];q["fresh_reviews"][0]["edition_sha256"]=sha(q["source"]);self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
  q=fixture();q["historical_reviews"][0]["edition"]="after";self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
 def test_order_and_same(self):
  q=fixture();a=self.result(q);q["historical_reviews"].reverse();self.assertEqual(self.result(q),a)
  q=fixture();q["target"]=copy.deepcopy(q["source"]);self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
  self.assertEqual(execute(b'{"source":{},"source":{},"target":{},"historical_reviews":[],"fresh_reviews":[]}'),(2,{"error":"invalid_request"}))
 def test_seeded_independent_hash_oracle(self):
  rng=random.Random(104013)
  for case in range(20):
   records=[rec("10.1234/A","r"+str(i)) for i in range(2+rng.randrange(4))];idx=rng.randrange(len(records));selected=records[idx]
   source={"records":records,"claims":[claim("C",["10.1234/a"])]}
   target=copy.deepcopy(source);target["claims"][0]["statement"]="New synthetic statement "+str(case)
   if case%4==1:target["records"][idx]["title"]="replacement"
   elif case%4==2:target["records"].append(copy.deepcopy(selected))
   elif case%4==3:target["records"]=[copy.deepcopy(selected)]
   rng.shuffle(target["records"])
   q={"source":source,"target":target,"historical_reviews":[],"fresh_reviews":[]};q["historical_reviews"]=[review(q,"before","C","10.1234/a","prefer_candidate",idx)]
   o=self.result(q);r=item(o,"C","10.1234/a")
   expected=[i for i,v in enumerate(target["records"]) if v["title"]==selected["title"]]
   status="target_now_linked" if len(target["records"])==1 else "candidate_absent_or_changed" if not expected else "candidate_hash_not_unique" if len(expected)>1 else "eligible_fresh_preference"
   self.assertEqual(r["status"],status)
   if status=="eligible_fresh_preference":self.assertEqual(r["target_candidate_index"],expected[0])
   self.assertFalse(r["fresh_review_recorded"]);self.assertFalse(r["automatic_transfer"])
 def test_bounds_and_no_history(self):
  q=fixture();q["historical_reviews"]=[];o=self.result(q);self.assertEqual(o["counts"]["historical_reviews"],0);self.assertEqual(o["revalidation"],[])
  q["fresh_reviews"]=[review(q,"after","C","10.1234/a","prefer_candidate",0)];self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
  q=fixture();q["historical_reviews"]=[q["historical_reviews"][0]]*257;self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
  q=fixture();q["target"]=None;self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
if __name__=="__main__":unittest.main()
