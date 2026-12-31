"""AQ05 V3-B contingency tests."""
import collections,itertools,json,pathlib,random,subprocess,sys,unittest
def execute(raw):
 p=subprocess.run([sys.executable,"-B",str(pathlib.Path(__file__).with_name("contingency.py"))],input=raw,capture_output=True)
 return p.returncode,json.loads(p.stdout)
def cli(q):return execute(json.dumps(q).encode())
def names(p):return ["T"+str(i) for i in range(p*p)]
def layout(p):
 # Independent direct point-incidence enumeration for unseeded fixture.
 n=names(p);out={}
 for c in range(p+1):
  for b in range(p):
   out[f"C{c+1:02d}-B{b+1:02d}"]=[n[x*p+y] for x in range(p) for y in range(p) if (x==b if c==p else (y-c*x)%p==b)]
 return out
def candidate(i,target,t):return {"id":i,"target_block_id":target,"treatments":t}
def fixture(p=2):
 l=layout(p);drop=list(l)[:2]
 return {"design":{"order":p,"treatments":names(p),"seed":""},"dropped_block_ids":drop,
         "candidates":[candidate("a",drop[0],l[drop[0]]),candidate("b",drop[1],l[drop[1]]),candidate("bad",drop[0],l[list(l)[-1]])],"max_replacements":2}
def score(rows,p,labels):
 # Direct count each pair and treatment and each class from records; no implementation helpers.
 allpairs=list(itertools.combinations(labels,2))
 counts=[sum(a in val and b in val for _,val in rows) for a,b in allpairs]
 reps=[sum(a in val for _,val in rows) for a in labels]
 classcounts=[sum(a in val for slot,val in rows if slot.startswith(f"C{c+1:02d}-")) for c in range(p+1) for a in labels]
 return (sum(n==0 for n in counts),sum(max(0,n-1) for n in counts),sum(max(0,p+1-n) for n in reps),sum(max(0,n-p-1) for n in reps),sum(n==0 for n in classcounts),sum(max(0,n-1) for n in classcounts))
def oracle(q,o):
 p=q["design"]["order"];labels=q["design"]["treatments"]
 rows=[(b["block_id"],b["treatments"]) for b in o["design"]["blocks"] if b["block_id"] not in q["dropped_block_ids"]]
 assert tuple(o["retained"]["score"])==score(rows,p,labels)
 options=[]
 for n in range(len(q["candidates"])+1):
  for group in itertools.combinations(q["candidates"],n):
   if len(group)>q["max_replacements"] or len({c["target_block_id"] for c in group})!=n:continue
   val=score(rows+[(c["target_block_id"],c["treatments"]) for c in group],p,labels)+(n,)
   options.append((val,tuple(sorted(c["id"] for c in group))))
 return sorted(options)
class Test(unittest.TestCase):
 def result(self,q):
  c,o=cli(q);self.assertEqual(c,0);return o
 def check(self,q):
  o=self.result(q);expected=oracle(q,o)
  self.assertEqual(tuple(o["best"]["objective"]),expected[0][0]);self.assertEqual(tuple(o["best"]["candidate_ids"]),expected[0][1])
  self.assertEqual(o["admissible_plans"],len(expected));self.assertEqual(o["enumerated_subsets"],2**len(q["candidates"]))
  self.assertEqual(o["optimal_objective_ties"],sum(v==expected[0][0] for v,_ in expected))
  self.assertFalse(o["applied"]);return o
 def test_restore(self):
  q=fixture(3);o=self.check(q);self.assertEqual(o["retained"]["score"][0],6);self.assertEqual(o["best"]["objective"],[0,0,0,0,0,0,2])
  self.assertEqual(o["best"]["candidate_ids"],["a","b"]);self.assertEqual(o["design"]["diagnostics"]["distinct_pairs"],36)
 def test_insufficient(self):
  q=fixture();q["max_replacements"]=1;o=self.check(q);self.assertEqual(o["best"]["objective"][0],1)
  q["candidates"]=[];q["max_replacements"]=0;o=self.check(q);self.assertEqual(o["best"]["candidate_ids"],[])
 def test_tie_and_target(self):
  q=fixture();a=q["candidates"][0];q["candidates"]=[a,candidate("z",a["target_block_id"],a["treatments"])]
  q["max_replacements"]=2;o=self.check(q);self.assertEqual(o["best"]["candidate_ids"],["a"]);self.assertEqual(o["optimal_objective_ties"],2);self.assertEqual(o["admissible_plans"],3)
 def test_no_drop(self):
  q=fixture();q["dropped_block_ids"]=[];q["candidates"]=[];q["max_replacements"]=0;o=self.check(q);self.assertEqual(o["retained"]["score"],[0,0,0,0,0,0])
 def test_p5_and_subset_cap(self):
  q=fixture(5);a=q["candidates"][0];q["candidates"]=[candidate("c"+str(i),a["target_block_id"],a["treatments"]) for i in range(12)];q["max_replacements"]=1
  o=self.check(q);self.assertEqual(o["enumerated_subsets"],4096);self.assertEqual(o["admissible_plans"],13);self.assertEqual(o["best"]["candidate_ids"],["c0"])
  q["candidates"].append(candidate("extra",a["target_block_id"],a["treatments"]));self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
 def test_refusal(self):
  for case in ["duplicate_drop","unknown_drop","wrong_target","unknown_treatment","duplicate_treatment","wrong_size","duplicate_id","bool_cap","large_prime"]:
   q=fixture()
   if case=="duplicate_drop":q["dropped_block_ids"].append(q["dropped_block_ids"][0])
   if case=="unknown_drop":q["dropped_block_ids"].append("other")
   if case=="wrong_target":q["candidates"][0]["target_block_id"]="C03-B01"
   if case=="unknown_treatment":q["candidates"][0]["treatments"]=["T0","other"]
   if case=="duplicate_treatment":q["candidates"][0]["treatments"]=["T0","T0"]
   if case=="wrong_size":q["candidates"][0]["treatments"]=["T0"]
   if case=="duplicate_id":q["candidates"][1]["id"]="a"
   if case=="bool_cap":q["max_replacements"]=True
   if case=="large_prime":q["design"]["order"]=7;q["design"]["treatments"]=names(7)
   self.assertEqual(cli(q),(2,{"error":"invalid_request"}))
  self.assertEqual(execute(b'{"design":{},"design":{}}'),(2,{"error":"invalid_request"}))
 def test_seeded_oracles(self):
  rng=random.Random(50142)
  for case in range(20):
   p=rng.choice([2,3]);q=fixture(p);q["design"]["seed"]="seed"+str(case)
   q["dropped_block_ids"]=rng.sample(list(layout(p)),rng.randint(1,3));q["max_replacements"]=rng.randint(0,len(q["dropped_block_ids"]))
   q["candidates"]=[candidate("x"+str(i),rng.choice(q["dropped_block_ids"]),rng.sample(names(p),p)) for i in range(rng.randint(0,6))]
   self.check(q)
if __name__=="__main__":unittest.main()
