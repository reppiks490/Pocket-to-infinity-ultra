"""AQ05 V3-A study handoff CLI tests."""
import collections,copy,itertools,json,pathlib,random,subprocess,sys,unittest
def execute(raw):
    p=subprocess.run([sys.executable,"-B",str(pathlib.Path(__file__).with_name("study_handoff.py"))],input=raw,capture_output=True)
    return p.returncode,json.loads(p.stdout)
def cli(req):return execute(json.dumps(req).encode())
def ids(p):return ["C%02d-B%02d"%(c,b) for c in range(1,p+2) for b in range(1,p+1)]
def fixture(p=2):
    blocks=ids(p)
    return {"design":{"order":p,"treatments":["T"+str(i) for i in range(p*p)],"seed":"v3"},
            "resources":[{"id":"lab-a","block_quota":p*(p+1)//2,"treatment_limit":p,"costs":{x:i for i,x in enumerate(blocks)}},
                         {"id":"lab-b","block_quota":p*(p+1)//2,"treatment_limit":p,"costs":{x:-i for i,x in enumerate(blocks)}}]}
class Test(unittest.TestCase):
    def result(self,q):
        c,o=cli(q);self.assertEqual(c,0);return o
    def independent(self,q,o):
        p=q["design"]["order"];rows=o["design"]["blocks"];resources=q["resources"]
        # Independent enumeration: all pairs once, each treatment repeated p+1, each class is a partition.
        reps=collections.Counter(t for row in rows for t in row["treatments"])
        self.assertEqual(reps,{t:p+1 for t in q["design"]["treatments"]})
        pairs=collections.Counter(tuple(sorted(z)) for row in rows for z in itertools.combinations(row["treatments"],2))
        self.assertEqual(pairs,{z:1 for z in itertools.combinations(sorted(q["design"]["treatments"]),2)})
        for c in set(r["parallel_class_id"] for r in rows):
            self.assertEqual(sorted(t for r in rows if r["parallel_class_id"]==c for t in r["treatments"]),sorted(q["design"]["treatments"]))
        possible=[]
        for choice in itertools.product(range(len(resources)),repeat=len(rows)):
            used=collections.Counter(choice)
            if any(used[i]>r["block_quota"] for i,r in enumerate(resources)):continue
            cost=[resources[j]["costs"][r["block_id"]] if resources[j]["treatment_limit"]>=p else None for j,r in zip(choice,rows)]
            if all(x is not None for x in cost):possible.append((sum(cost),choice))
        if possible:
            cost,assignment=min(possible);self.assertEqual(o["status"],"optimal")
            self.assertEqual(o["solver"]["cost"],cost);self.assertEqual(tuple(o["solver"]["columns"]),assignment)
            self.assertEqual([x["block_id"] for x in o["assignments"]],[r["block_id"] for r in rows])
            self.assertEqual([x["resource_id"] for x in o["assignments"]],[resources[j]["id"] for j in assignment])
            self.assertEqual([x["treatments"] for x in o["assignments"]],[r["treatments"] for r in rows])
            self.assertEqual(o["balance"]["before"],o["balance"]["after"])
        else:
            self.assertEqual(o["status"],"infeasible");self.assertIsNone(o["balance"]["after"]);self.assertEqual(o["assignments"],[])
            w=o["witness"];subset=w["block_ids"]
            neighbors={j for j,r in enumerate(resources) if r["treatment_limit"]>=p and any(r["costs"][b] is not None for b in subset)}
            self.assertEqual(w["resource_ids"],[resources[j]["id"] for j in sorted(neighbors)])
            self.assertEqual(w["neighbor_capacity"],sum(resources[j]["block_quota"] for j in neighbors))
            self.assertEqual(w["deficiency"],len(subset)-w["neighbor_capacity"]);self.assertGreater(w["deficiency"],0)
    def test_complete_design_assignment(self):
        q=fixture();self.independent(q,self.result(q))
    def test_p3_boundary(self):
        q=fixture(3);o=self.result(q);self.independent(q,o);self.assertEqual(len(o["assignments"]),12)
        self.assertEqual(o["balance"]["after"]["distinct_pairs"],36)
    def test_forbidden_and_size(self):
        q=fixture();q["resources"][0]["treatment_limit"]=1
        o=self.result(q);self.independent(q,o);self.assertEqual(o["witness"]["resource_ids"],["lab-b"])
    def test_subset_deficiency(self):
        q=fixture();q["resources"][0]["block_quota"]=2;q["resources"][1]["block_quota"]=6
        for k in ids(2)[:3]:q["resources"][1]["costs"][k]=None
        self.independent(q,self.result(q))
    def test_invalid(self):
        q=fixture();bad=[]
        for edit in ("missing_cost","unknown_cost","bool_quota","duplicate_resource","p5","fraction","too_many"):
            t=copy.deepcopy(q)
            if edit=="missing_cost":t["resources"][0]["costs"].pop(ids(2)[0])
            if edit=="unknown_cost":t["resources"][0]["costs"]["other"]=1
            if edit=="bool_quota":t["resources"][0]["block_quota"]=True
            if edit=="duplicate_resource":t["resources"][1]["id"]="lab-a"
            if edit=="p5":t["design"]["order"]=5;t["design"]["treatments"]=[str(i) for i in range(25)]
            if edit=="fraction":t["resources"][0]["costs"][ids(2)[0]]=0.5
            if edit=="too_many":t["resources"][0]["block_quota"]=12;t["resources"][1]["block_quota"]=12
            bad.append(t)
        for t in bad:self.assertEqual(cli(t),(2,{"error":"invalid_request"}))
        self.assertEqual(execute(b'{"design":{},"design":{},"resources":[]}'),(2,{"error":"invalid_request"}))
    def test_seeded_oracles(self):
        rng=random.Random(50503)
        for case in range(25):
            q=fixture();q["design"]["seed"]="s"+str(case)
            for r in q["resources"]:
                r["block_quota"]=rng.randrange(0,7);r["treatment_limit"]=rng.choice([1,2,3])
                r["costs"]={c:rng.choice([None,-8,-1,0,5]) for c in ids(2)}
            self.independent(q,self.result(q))
    def test_reproducible(self):
        q=fixture();self.assertEqual(self.result(q),self.result(q))
if __name__=="__main__":unittest.main()
