"""AQ09 V3-C policy edition impact tests."""
import copy,itertools,json,pathlib,random,subprocess,sys,unittest
def generate(q):
 from policy_impact import _profile
 return _profile["build"](q)
def execute(raw):
 p=subprocess.run([sys.executable,"-B",str(pathlib.Path(__file__).with_name("policy_impact.py"))],input=raw,capture_output=True)
 return p.returncode,json.loads(p.stdout)
def cli(a,b,ar=None,br=None):return execute(json.dumps({"before":{"request":a,"receipt":generate(a) if ar is None else ar},"after":{"request":b,"receipt":generate(b) if br is None else br}}).encode())
def prof(id,minu,maxu,cap,u,f=0):
 return {"id":id,"constraints":{"min_units":minu,"max_units":maxu,"max_worst_cost_cents":cap},"uncertainty":{"reserve_per_unit_cents":u,"fixed_reserve_cents":f}}
def fixture():
 a={"assumptions":{"title":"Synthetic policy impact","quantities":[2,4],"unit_cost_cents":[3,9],"batches":[1,3],"fixed_cost_cents":5},
    "profiles":[prof("low",2,9,100,0),prof("high",4,12,90,4,3),prof("strict",6,12,100,1)]}
 b=copy.deepcopy(a);b["profiles"][0]["constraints"]["min_units"]=4;b["profiles"][1]["uncertainty"]["reserve_per_unit_cents"]=1;b["profiles"][2]=prof("new",2,12,120,2)
 return a,b
def oracle(q):
 a=q["assumptions"];profiles={}
 for p in q["profiles"]:
  c=p["constraints"];u=p["uncertainty"];rows={}
  for i,(qty,unit,b) in enumerate(itertools.product(a["quantities"],a["unit_cost_cents"],a["batches"]),1):
   units=qty*b;worst=a["fixed_cost_cents"]+u["fixed_reserve_cents"]+units*(unit+u["reserve_per_unit_cents"]);reasons=[]
   if units<c["min_units"]:reasons.append("below_min_units")
   if units>c["max_units"]:reasons.append("above_max_units")
   if worst>c["max_worst_cost_cents"]:reasons.append("above_worst_cost_limit")
   rows[i]={"worst_cost_cents":worst,"reserve_per_unit_total_cents":units*u["reserve_per_unit_cents"],"fixed_reserve_cents":u["fixed_reserve_cents"],"feasible":not reasons,"reasons":reasons}
  feasible=[r["worst_cost_cents"] for r in rows.values() if r["feasible"]]
  for r in rows.values():r["competition_rank"]=1+sum(x<r["worst_cost_cents"] for x in feasible) if r["feasible"] else None
  profiles[p["id"]]=rows
 common=set.intersection(*({i for i,r in rows.items() if r["feasible"]} for rows in profiles.values()))
 out={}
 for i in common:
  costs=[r[i]["worst_cost_cents"] for r in profiles.values()]
  regrets=[r[i]["worst_cost_cents"]-min(v["worst_cost_cents"] for v in r.values() if v["feasible"]) for r in profiles.values()]
  out[i]={"max_worst_cost_cents":max(costs),"max_regret_cents":max(regrets)}
 return profiles,out
class Test(unittest.TestCase):
 def result(self,a,b,ar=None,br=None):
  c,o=cli(a,b,ar,br);self.assertEqual(c,0);return o
 def check(self,a,b):
  o=self.result(a,b);aa,ac=oracle(a);bb,bc=oracle(b)
  self.assertTrue(o["nominal_workbook"]["unchanged_exact_bytes"]);self.assertEqual(o["nominal_workbook"]["literal_formula_cache_changes"],0)
  self.assertEqual([r["profile_id"] for r in o["profiles"]],sorted(set(aa)|set(bb)))
  for p in o["profiles"]:
   pid=p["profile_id"];self.assertEqual(p["status"],"matched" if pid in aa and pid in bb else "introduced" if pid in bb else "withdrawn")
   for row in p["scenario_changes"]:
    i=row["scenario"];x=aa.get(pid,{}).get(i);y=bb.get(pid,{}).get(i)
    self.assertEqual(row["before"],x);self.assertEqual(row["after"],y)
    self.assertEqual(row["worst_cost_delta_cents"],None if x is None or y is None else y["worst_cost_cents"]-x["worst_cost_cents"])
    self.assertEqual(row["rank_delta"],None if x is None or y is None or x["competition_rank"] is None or y["competition_rank"] is None else y["competition_rank"]-x["competition_rank"])
  for row in o["common_scenario_changes"]:
   i=row["scenario"];x=ac.get(i);y=bc.get(i);self.assertEqual(row["before"],x);self.assertEqual(row["after"],y)
   self.assertEqual(row["regret_delta_cents"],None if x is None or y is None else y["max_regret_cents"]-x["max_regret_cents"])
  self.assertIsNone(o["selected_id"]);return o
 def test_revision(self):
  a,b=fixture();o=self.check(a,b)
  self.assertEqual([p["profile_id"] for p in o["profiles"] if p["status"]=="introduced"],["new"])
  self.assertEqual([p["profile_id"] for p in o["profiles"] if p["status"]=="withdrawn"],["strict"])
  self.assertEqual(o["common_before_ids"],[2,4]);self.assertEqual(o["common_after_ids"],[2,4,5,7]);p=next(v for v in o["profiles"] if v["profile_id"]=="high");self.assertEqual(p["policy_edits"],[{"field":"uncertainty.reserve_per_unit_cents","before":4,"after":1}])
 def test_no_change_and_order(self):
  a,b=fixture();b=copy.deepcopy(a);b["profiles"].reverse();o=self.check(a,b);self.assertTrue(all(not p["policy_edits"] for p in o["profiles"]));self.assertTrue(all(not r["changed"] for p in o["profiles"] for r in p["scenario_changes"]))
 def test_ties_and_empty(self):
  a,b=fixture();a["assumptions"]={"title":"ties","quantities":[2,4],"unit_cost_cents":[3],"batches":[1,2],"fixed_cost_cents":0};b=copy.deepcopy(a)
  a["profiles"]=[prof("a",4,4,100,0),prof("b",4,4,100,2)];b["profiles"]=[prof("a",4,4,100,2),prof("b",9,10,100,2)]
  o=self.check(a,b);self.assertEqual(o["common_before_ids"],[2,3]);self.assertEqual(o["common_after_ids"],[])
  p=next(x for x in o["profiles"] if x["profile_id"]=="a");self.assertEqual([r["before"]["competition_rank"] for r in p["scenario_changes"]],[None,1,1,None])
 def test_refusal(self):
  a,b=fixture();ar=generate(a);br=generate(b)
  for case in ("rank","bool","hash","workbook","profile"):
   x=copy.deepcopy(br)
   if case=="rank":x["comparison"]["least_max_regret_ids"]=[99]
   if case=="bool":x["scenario_identities"][0]["scenario"]=True
   if case=="hash":x["profiles"][0]["profile_full_receipt_sha256"]="0"*64
   if case=="workbook":x["nominal_workbook_base64"]="bad"
   if case=="profile":x["profiles"][0]["constraints"]["min_units"]+=1
   self.assertEqual(cli(a,b,ar,x),(2,{"error":"invalid_request"}))
  b["assumptions"]["quantities"].reverse();self.assertEqual(cli(a,b),(2,{"error":"invalid_request"}))
  self.assertEqual(execute(b'{"before":{},"before":{},"after":{}}'),(2,{"error":"invalid_request"}))
 def test_boundary(self):
  a,b=fixture();a["assumptions"]["quantities"]=list(range(1,8));a["assumptions"]["unit_cost_cents"]=[1,2];a["assumptions"]["batches"]=[1,2]
  a["profiles"]=[prof("p"+str(i),1,50,2000,i) for i in range(8)]
  b=copy.deepcopy(a);b["profiles"][0]["uncertainty"]["reserve_per_unit_cents"]=11;self.check(a,b)
 def test_seeded(self):
  rng=random.Random(90301)
  for case in range(16):
   a,b=fixture()
   a["assumptions"]["quantities"]=rng.sample(range(1,10),2);a["assumptions"]["unit_cost_cents"]=rng.sample(range(0,10),2);a["assumptions"]["batches"]=rng.sample(range(1,5),2)
   b["assumptions"]=copy.deepcopy(a["assumptions"])
   for q in (a,b):
    for p in q["profiles"]:
     p["constraints"]["min_units"]=rng.randint(0,10);p["constraints"]["max_units"]=rng.randint(11,35);p["constraints"]["max_worst_cost_cents"]=rng.randint(0,250);p["uncertainty"]["reserve_per_unit_cents"]=rng.randint(0,10)
   self.check(a,b)
if __name__=="__main__":unittest.main()
