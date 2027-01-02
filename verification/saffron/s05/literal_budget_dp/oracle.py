"""Independent finite dynamic-programming check of minimum contiguous parts."""
from itertools import product
from random import Random
import json
from row_budget import plan
def reference(rows,h,L,U):
    n=len(rows); dp=[n+1]*(n+1);dp[0]=0
    for end in range(1,n+1):
        for start in range(max(0,end-L),end):
            if h+sum(rows[start:end])<=U:dp[end]=min(dp[end],dp[start]+1)
    return None if dp[n]>n else dp[n]
def run():
    cases=refusals=mutants=0
    def check(rows,h,L,U):
        nonlocal cases,refusals,mutants
        a=dict(header_units=h,row_units=rows,row_limit=L,unit_limit=U)
        expect=reference(rows,h,L,U)
        try:r=plan(a)
        except ValueError:
            assert expect is None;refusals+=1;return
        assert expect is not None and r['part_count']==expect
        offsets=[0];total=0
        for x in r['parts']:
            i,j=x['start'],x['end_exclusive'];assert i==offsets[-1] and 0<j-i<=L
            assert x['literal_units']==h+sum(rows[i:j])<=U
            assert x['unit_slack']==U-x['literal_units'];offsets.append(j);total+=j-i
        assert offsets[-1]==len(rows)==total
        if (len(rows)+L-1)//L!=expect:mutants+=1
        cases+=1
    for n in range(1,6):
        for v in product(range(4),repeat=n):
            for h,L,U in product(range(3),range(1,5),range(1,8)):
                if U>=h:check(list(v),h,L,U)
    rng=Random(93)
    for _ in range(12):
        check([rng.randrange(1,100001) for i in range(512)],1000,127,250000)
    return dict(valid_cases=cases,expected_infeasible=refusals,row_only_counterexamples=mutants,maximum_rows=512,mismatches=0,scope='Local synthetic independent DP, not Office or deployed.')
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
