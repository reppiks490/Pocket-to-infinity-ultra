"""AQ05 V3-C resource incidence tests."""
import copy,itertools,json,pathlib,random,subprocess,sys,unittest
from fractions import Fraction
def generate(q):
 from resource_incidence import _allocation
 return _allocation["build"](q)
def execute(raw):
 p=subprocess.run([sys.executable,"-B",str(pathlib.Path(__file__).with_name("resource_incidence.py"))],input=raw,capture_output=True)
 return p.returncode,json.loads(p.stdout)
def cli(q,receipt=None):return execute(json.dumps({"request":q,"allocation_receipt":generate(q) if receipt is None else receipt}).encode())
def fixture(p=2):
 ids=[f"C{c:02d}-B{b:02d}" for c in range(1,p+2) for b in range(1,p+1)]
 return {"design":{"order":p,"treatments":["T"+str(i) for i in range(p*p)]},"resources":[
  {"id":"a","block_quota":p*(p+1)//2,"treatment_limit":p,"costs":{i:0 for i in ids}},
  {"id":"b","block_quota":p*(p+1)//2,"treatment_limit":p,"costs":{i:0 for i in ids}},
  {"id":"unused","block_quota":0,"treatment_limit":p,"costs":{i:0 for i in ids}}]}
def frac(x):return None if x is None else Fraction(x["numerator"],x["denominator"])
class Test(unittest.TestCase):
 def result(self,q,r=None):
  c,o=cli(q,r);self.assertEqual(c,0);return o
 def check(self,q):
  r=generate(q);o=self.result(q,r)
  self.assertTrue(o["receipt_verified_exact"]);self.assertEqual(o["allocation_status"],r["status"])
  if r["status"]=="infeasible":self.assertIsNone(o["resource_strata"]);self.assertIsNone(o["global_incidence"]);self.assertEqual(o["witness"],r["witness"]);return o
  names=sorted(r["design"]["treatments"]);pairs=list(itertools.combinations(names,2));assign=r["assignments"]
  for s,resource in zip(o["resource_strata"],q["resources"]):
   rows=[b for b in assign if b["resource_id"]==resource["id"]];self.assertEqual(s["resource_id"],resource["id"]);self.assertEqual(s["block_ids"],[b["block_id"] for b in rows])
   counts={n:sum(n in b["treatments"] for b in rows) for n in names}
   self.assertEqual({a["treatment"]:a["count"] for a in s["treatment_incidence"]},counts)
   self.assertEqual(s["absent_treatments"],[n for n in names if counts[n]==0])
   self.assertEqual(s["treatment_count_spread"],max(counts.values())-min(counts.values()) if rows else None)
   for a in s["treatment_incidence"]:self.assertEqual(frac(a["per_block_rate"]),Fraction(counts[a["treatment"]],len(rows)) if rows else None)
   bypair={pair:sum(all(n in b["treatments"] for n in pair) for b in rows) for pair in pairs}
   self.assertEqual({tuple(a["pair"]):a["count"] for a in s["pair_incidence"]},bypair)
   self.assertEqual(s["absent_pairs"],[list(pair) for pair in pairs if bypair[pair]==0])
   for a in s["pair_incidence"]:self.assertEqual(frac(a["per_block_rate"]),Fraction(bypair[tuple(a["pair"])],len(rows)) if rows else None)
  self.assertTrue(o["conservation"]["all_treatment_counts_conserved"]);self.assertTrue(o["conservation"]["all_pair_counts_conserved"]);self.assertTrue(o["global_incidence"]["balanced"])
  for a in o["cross_treatment_incidence"]:
   rates=[frac(v["per_block_rate"]) for v in a["resource_counts"] if v["per_block_rate"] is not None]
   self.assertEqual(frac(a["active_rate_spread"]),max(rates)-min(rates) if rates else None)
  for a in o["cross_pair_incidence"]:
   self.assertEqual(sum(v["count"] for v in a["resource_counts"]),1)
  return o
 def test_balanced_global_lopsided_resource(self):
  q=fixture();o=self.check(q);self.assertEqual(o["resource_strata"][0]["treatment_count_spread"],1)
  self.assertEqual(o["resource_strata"][2]["status"],"unused_resource");self.assertIsNone(o["resource_strata"][2]["treatment_count_spread"])
  self.assertEqual(len(o["resource_strata"][2]["absent_pairs"]),6)
 def test_p3_bound(self):self.check(fixture(3))
 def test_one_resource(self):
  q=fixture();q["resources"]=q["resources"][:1];q["resources"][0]["block_quota"]=6
  o=self.check(q);self.assertEqual(o["resource_strata"][0]["absent_treatments"],[]);self.assertEqual(o["resource_strata"][0]["absent_pairs"],[])
 def test_infeasible(self):
  q=fixture();q["resources"][0]["block_quota"]=1;q["resources"][1]["block_quota"]=1
  self.check(q)
 def test_tamper(self):
  q=fixture();r=generate(q)
  for key in ("assignment","resource","global","bool","hash"):
   a=copy.deepcopy(r)
   if key=="assignment":a["assignments"][0]["resource_id"]="other"
   if key=="resource":a["resource_observations"][0]["used_blocks"]+=1
   if key=="global":a["balance"]["after"]["distinct_pairs"]+=1
   if key=="bool":a["assignments"][0]["cost"]=False
   if key=="hash":a["pins"]["design_sha256"]="0"*64
   self.assertEqual(cli(q,a),(2,{"error":"invalid_request"}))
  self.assertEqual(execute(b'{"request":{},"request":{},"allocation_receipt":{}}'),(2,{"error":"invalid_request"}))
 def test_seeded(self):
  rng=random.Random(505031)
  for case in range(20):
   p=rng.choice([2,3]);q=fixture(p);q["design"]["seed"]="s"+str(case)
   for r in q["resources"][:2]:
    r["block_quota"]=rng.randrange(0,7);r["treatment_limit"]=rng.choice([p-1,p]);r["costs"]={k:rng.choice([None,-3,0,4]) for k in r["costs"]}
   self.check(q)
if __name__=="__main__":unittest.main()
