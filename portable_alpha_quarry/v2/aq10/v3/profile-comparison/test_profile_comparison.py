"""AQ10 V3-B fixed profile comparison tests."""
import base64,hashlib,itertools,json,pathlib,random,subprocess,sys,unittest
def execute(raw):
 p=subprocess.run([sys.executable,"-B",str(pathlib.Path(__file__).with_name("profile_comparison.py"))],input=raw,capture_output=True)
 return p.returncode,json.loads(p.stdout)
def cli(q):return execute(json.dumps(q).encode())
def profile(id,minu,maxu,ceiling,reserve,fixed=0):
 return {"id":id,"constraints":{"min_units":minu,"max_units":maxu,"max_worst_cost_cents":ceiling},"uncertainty":{"reserve_per_unit_cents":reserve,"fixed_reserve_cents":fixed}}
def example():
 return {"assumptions":{"title":"Synthetic profiles","quantities":[2,4],"unit_cost_cents":[3,9],"batches":[1,3],"fixed_cost_cents":5},
         "profiles":[profile("low",2,9,100,0),profile("high",4,12,90,4,3),profile("strict",6,12,100,1)]}
def oracle(q):
 a=q["assumptions"];rows=list(itertools.product(a["quantities"],a["unit_cost_cents"],a["batches"]));profiles={}
 for profile in q["profiles"]:
  c=profile["constraints"];u=profile["uncertainty"];v={}
  for i,(qty,cost,b) in enumerate(rows,1):
   units=qty*b;worst=a["fixed_cost_cents"]+u["fixed_reserve_cents"]+units*(cost+u["reserve_per_unit_cents"])
   reasons=[]
   if units<c["min_units"]:reasons.append("below_min_units")
   if units>c["max_units"]:reasons.append("above_max_units")
   if worst>c["max_worst_cost_cents"]:reasons.append("above_worst_cost_limit")
   v[i]=(worst,reasons)
  feasible=[i for i,(w,r) in v.items() if not r]
  best=min((v[i][0] for i in feasible),default=None)
  profiles[profile["id"]]=(v,feasible,best,[i for i in feasible if v[i][0]==best])
 common=sorted(set.intersection(*(set(v[1]) for v in profiles.values())))
 result=[]
 for i in common:
  costs=[v[0][i][0] for v in profiles.values()]
  regret=[v[0][i][0]-v[2] for v in profiles.values()]
  result.append((i,max(costs),max(regret)))
 return profiles,common,result
class Test(unittest.TestCase):
 def result(self,q):
  c,o=cli(q);self.assertEqual(c,0);return o
 def check(self,q):
  o=self.result(q);profs,common,rows=oracle(q)
  self.assertEqual(o["comparison"]["common_feasible_ids"],common)
  self.assertEqual([(r["scenario"],r["max_worst_cost_cents"],r["max_regret_cents"]) for r in o["comparison"]["common_scenarios"]],rows)
  for r in o["profiles"]:
   v,feas,best,ties=profs[r["id"]]
   self.assertEqual(r["feasible_ids"],feas);self.assertEqual(r["profile_best_worst_cost_cents"],best);self.assertEqual(r["profile_best_ids"],ties)
   self.assertEqual({x["scenario"]:(x["worst_case_cost_cents"],x["reasons"]) for x in r["scenario_results"]},v)
   self.assertEqual(r["workbook_reconciliation"]["workbook_sha256"],o["nominal_workbook_sha256"])
   self.assertEqual(r["control_summary"]["status"],"pass")
   self.assertEqual(r["dependency_summary"]["verdict"],"clear")
  self.assertEqual(o["comparison"]["least_max_cost_ids"],[r[0] for r in rows if r[1]==min(v[1] for v in rows)] if rows else [])
  self.assertEqual(o["comparison"]["least_max_regret_ids"],[r[0] for r in rows if r[2]==min(v[2] for v in rows)] if rows else [])
  self.assertIsNone(o["comparison"]["selected_id"])
  self.assertEqual(hashlib.sha256(base64.b64decode(o["nominal_workbook_base64"])).hexdigest(),o["nominal_workbook_sha256"])
  return o
 def test_common(self):
  o=self.check(example());self.assertEqual(o["comparison"]["common_feasible_ids"],[2,4]);self.assertEqual(o["comparison"]["least_max_regret_ids"],[2]);self.assertEqual(o["comparison"]["common_scenarios"][0]["max_regret_cents"],14)
 def test_empty(self):
  q=example();q["profiles"][0]["constraints"]["max_units"]=2
  self.assertEqual(self.check(q)["comparison"]["status"],"no_common_feasible")
  q["profiles"][1]["constraints"]["max_worst_cost_cents"]=0
  o=self.check(q);self.assertIsNone(next(p for p in o["profiles"] if p["id"]=="high")["profile_best_worst_cost_cents"])
 def test_ties(self):
  q=example();q["assumptions"]["quantities"]=[2,4];q["assumptions"]["batches"]=[1,2];q["assumptions"]["unit_cost_cents"]=[3]
  q["profiles"]=[profile("a",4,4,100,0),profile("b",4,4,100,3)]
  o=self.check(q);self.assertEqual(o["comparison"]["least_max_regret_ids"],[2,3]);self.assertEqual(o["comparison"]["least_max_cost_ids"],[2,3])
 def test_profile_order(self):
  q=example();a=self.check(q);q["profiles"].reverse();self.assertEqual(a,self.check(q))
 def test_bound(self):
  q=example();q["assumptions"]["quantities"]=list(range(1,8));q["assumptions"]["unit_cost_cents"]=[1,2];q["assumptions"]["batches"]=[1,2]
  q["profiles"]=[profile("p"+str(i),1,100,1000,i) for i in range(8)]
  self.check(q)
  q["profiles"].append(profile("ex",1,100,1000,4));self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
  q["profiles"].pop();q["assumptions"]["quantities"].append(8);self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
 def test_refusals(self):
  for case in ("one","duplicate","bad_reserve","bad_constraint","unknown","bad_id","extreme"):
   q=example()
   if case=="one":q["profiles"]=q["profiles"][:1]
   if case=="duplicate":q["profiles"][1]["id"]=q["profiles"][0]["id"]
   if case=="bad_reserve":q["profiles"][0]["uncertainty"]["reserve_per_unit_cents"]=True
   if case=="bad_constraint":q["profiles"][0]["constraints"]["min_units"]=100
   if case=="unknown":q["profiles"][0]["new_assumptions"]={}
   if case=="bad_id":q["profiles"][0]["id"]="<unsafe>"
   if case=="extreme":q["assumptions"]["quantities"]=[100000];q["assumptions"]["batches"]=[1000];q["assumptions"]["unit_cost_cents"]=[10000000]
   self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
  self.assertEqual(execute(b'{"assumptions":{},"assumptions":{},"profiles":[]}'),(2,{"error":"invalid_request"}))
 def test_seeded(self):
  rng=random.Random(10214)
  for _ in range(20):
   q=example();q["assumptions"]["quantities"]=rng.sample(range(1,10),2);q["assumptions"]["batches"]=rng.sample(range(1,5),2);q["assumptions"]["unit_cost_cents"]=rng.sample(range(0,10),2)
   q["profiles"]=[profile("p"+str(i),rng.randint(0,10),rng.randint(11,35),rng.randint(0,200),rng.randint(0,7),rng.randint(0,9)) for i in range(2+rng.randrange(3))]
   self.check(q)
if __name__=="__main__":unittest.main()
