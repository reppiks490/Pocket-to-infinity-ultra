"""Compare exact Python source with independent Node BigInt finite-grid oracle."""
import itertools,json,subprocess,random
from rank_bounds import calculate
def main():
    rng=random.Random(721837)
    boxes=[(0,0),(0,1),(1,2),(2,2)]
    cases=list(itertools.product(boxes,repeat=3))
    cases.extend(tuple(tuple(sorted((rng.randrange(-8,9),rng.randrange(-8,9)))) for _ in range(4)) for _ in range(160))
    cases.extend(((10**25+i,10**25+i),(10**25+i+1,10**25+i+2),(10**25+i+3,10**25+i+3)) for i in range(60))
    encoded=[[[str(x),str(y)] for x,y in c] for c in cases]
    # Fixed own reviewed JS oracle, no arbitrary command/input dispatch.
    got=json.loads(subprocess.check_output(["node","node_oracle.mjs"],input=json.dumps(encoded).encode(),timeout=30))
    checks=assignments=naive=0
    for i,(boxes,received) in enumerate(zip(encoded,got)):
        expected=calculate({"items":dict((str(j),x) for j,x in enumerate(boxes))})["items"]
        a=[[expected[str(j)][k] for k in ("rank_min","rank_max","possible_ties","certain_ties")] for j in range(len(boxes))]
        assert a==received["bounds"],i
        checks+=len(a)*4;assignments+=received["assignments"]
        if i>=len(cases)-60:
            naive+=int(len(set(float(v) for row in boxes for v in row))==1)
    assert len(got)==len(cases)
    expected=calculate({"items":dict((str(j),x) for j,x in enumerate(encoded[0]))})["items"]
    reference=[[expected[str(j)][k] for k in ("rank_min","rank_max","possible_ties","certain_ties")] for j in range(len(encoded[0]))]
    altered=[v[:] for v in got[0]["bounds"]];altered[0][1]+=1
    assert reference!=altered
    print(json.dumps({"cases":len(cases),"rank_tie_checks":checks,"grid_assignments":assignments,"naive_float_collapse_cases":naive,"mismatches":0,"altered_bounds_rejected":True,"scope":"Independent BigInt integer-endpoint subset; not installed Pocket host."},sort_keys=True,indent=2))
if __name__=="__main__":main()
