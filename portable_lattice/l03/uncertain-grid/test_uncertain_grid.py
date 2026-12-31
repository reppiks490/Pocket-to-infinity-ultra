import itertools,json,subprocess,sys,unittest,random
from pathlib import Path
P=Path(__file__).resolve().parent
def ts(n):return f"2026-01-01T00:00:{n:02d}Z"
def request(ranges, n=6,step=1):
    return dict(start=ts(0),end=ts(n),step_seconds=step,observations=[dict(id=f"o{i}",earliest=ts(a),end_exclusive=ts(b)) for i,(a,b) in enumerate(ranges)])
def call(req,raw=None):
    return subprocess.run([sys.executable,"-I","-B",str(P/"uncertain_grid.py")],input=raw if raw is not None else json.dumps(req).encode(),capture_output=True)
def oracle(ranges,n,step):
    # Independent explicit assignment enumeration: each observation may be
    # unassigned, or use exactly one contained grid point. Enumerate all.
    points=list(range(0,n,step))
    edges=[{j for j,t in enumerate(points) if a<=t<b} for a,b in ranges]
    outcomes=set()
    def search(i,used):
        if i==len(edges):outcomes.add(frozenset(used));return
        search(i+1,used)
        for j in edges[i]-used:search(i+1,used|{j})
    search(0,set())
    k=max(map(len,outcomes));optimal=[s for s in outcomes if len(s)==k]
    statuses=["forced" if all(j in s for s in optimal) else "optional" if any(j in s for s in optimal) else "uncoverable" for j in range(len(points))]
    return edges,k,statuses
class Test(unittest.TestCase):
    def run_ok(self,r):
        q=call(r);self.assertEqual(q.returncode,0,q.stderr.decode());return json.loads(q.stdout)
    def reject(self,r=None,raw=None):
        q=call(r,raw);self.assertEqual(q.returncode,2,q.stderr.decode());self.assertEqual(q.stdout,b"");self.assertEqual(json.loads(q.stderr)["error"],"INVALID_INPUT")
    def assert_oracle(self,ranges,n,step):
        x=self.run_ok(request(ranges,n,step));edges,k,statuses=oracle(ranges,n,step)
        self.assertEqual(x["maximum_distinct_coverage"],k)
        self.assertEqual([b["status"] for b in x["buckets"]],statuses)
        self.assertEqual([set(o["feasible_bucket_indices"]) for o in x["observations"]],edges)
        C=x["minimum_vertex_cover"];L=set(C["observation_ids"]);R=set(C["bucket_indices"])
        self.assertEqual(len(L)+len(R),k);self.assertTrue(all(f"o{i}" in L or j in R for i,e in enumerate(edges) for j in e))
        M=x["maximum_matching_witness"]
        self.assertEqual(len(M),k);self.assertEqual(len({m["observation_id"] for m in M}),k);self.assertEqual(len({m["bucket_index"] for m in M}),k)
        self.assertTrue(all(m["bucket_index"] in edges[int(m["observation_id"][1:])] for m in M))
        H=x["hall_bottleneck"];A={int(s[1:]) for s in H["observation_ids"]};N=set(H["neighbor_bucket_indices"])
        self.assertEqual(N,set().union(*(edges[i] for i in A)));self.assertEqual(len(A)-len(N),len(ranges)-k)
        self.assertFalse(x["actual_timestamps_inferred"])
    def test_hall_bottleneck(self):self.assert_oracle([(0,1),(0,1),(0,1),(1,4)],4,1)
    def test_multiple_optima(self):self.assert_oracle([(0,3)],4,1)
    def test_excluded_endpoint(self):self.assert_oracle([(0,2),(2,4),(4,6)],4,2)
    def test_exact_single_second_cases(self):self.assert_oracle([(0,1),(0,1),(1,2),(2,3),(6,7)],6,2)
    def test_empty(self):
        self.assert_oracle([],0,1);self.assert_oracle([],6,2);self.assert_oracle([(0,1)],0,1)
    def test_zero_width_rejected(self):self.reject(request([(2,2)]))
    def test_reversed_rejected(self):self.reject(request([(3,2)]))
    def test_duplicate_id(self):
        r=request([(0,2),(1,2)]);r["observations"][1]["id"]="o0";self.reject(r)
    def test_invalid_timestamp(self):
        r=request([(0,2)]);r["observations"][0]["earliest"]="2026-01-01T00:00:00+00:00";self.reject(r)
    def test_bad_step(self):
        for x in [0,True,-1,1.5]:r=request([]);r["step_seconds"]=x;self.reject(r)
    def test_duplicate_json(self):self.reject(raw=b'{"start":1,"start":2}')
    def test_bounds(self):
        self.reject(request([(0,1)]*65))
        r=request([]);r["end"]="2026-01-01T00:01:05Z";self.reject(r)
        self.reject(raw=b" "*262145)
    def test_64_boundary(self):
        r=request([(0,59)]*64);r["end"]="2026-01-01T00:01:04Z"
        x=self.run_ok(r);self.assertEqual(x["maximum_distinct_coverage"],59);self.assertEqual(x["hall_bottleneck"]["deficiency"],5)
    def test_exhaustive_small_oracle(self):
        # All sequences of two intervals from the six positive ranges on 3 points.
        intervals=[(a,b) for a in range(3) for b in range(a+1,4)]
        for r in itertools.product(intervals,repeat=2):self.assert_oracle(list(r),3,1)
    def test_seeded_oracle(self):
        rng=random.Random(313)
        for _ in range(120):
            n=rng.randrange(0,7);step=rng.randrange(1,4)
            ranges=[]
            for i in range(rng.randrange(0,7)):
                a=rng.randrange(0,7);b=rng.randrange(a+1,8);ranges.append((a,b))
            self.assert_oracle(ranges,n,step)
    def test_exact_degenerate_consistency_with_original_cli(self):
        times=[0,0,1,2,6]
        r=request([(t,t+1) for t in times],6,2)
        x=self.run_ok(r)
        old=dict(start=r["start"],end=r["end"],step_seconds=2,observations=[ts(t) for t in times])
        q=subprocess.run([sys.executable,"-I","-B",str(P.parent/"grid_coverage.py")],input=json.dumps(old).encode(),capture_output=True)
        self.assertEqual(q.returncode,0)
        actual=json.loads(q.stdout)
        self.assertEqual(x["maximum_distinct_coverage"],actual["observed_buckets"])
        self.assertEqual(x["classification_counts"]["forced"],actual["observed_buckets"])
        self.assertEqual(x["unmatched_at_maximum_coverage"],len(times)-actual["observed_buckets"])
if __name__=="__main__":unittest.main()
