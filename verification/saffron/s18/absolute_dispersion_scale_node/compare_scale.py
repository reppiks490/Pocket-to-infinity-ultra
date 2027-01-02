import json,subprocess,time,hashlib
from fractions import Fraction
from benchmark import fixtures
from dispersion_display import evaluate,METRICS
def execute(name,ds):
    start=time.perf_counter()
    r=subprocess.run(['node',name],input=json.dumps(ds),text=True,capture_output=True,check=True,timeout=15)
    return json.loads(r.stdout),round(time.perf_counter()-start,4)
def main():
    ds=[dict(d,places=p,mode=m) for d in fixtures().values() for p in (0,2,40) for m in ('half_even','half_up')]
    out,t=execute('scale_oracle.mjs',ds);assert len(out)==len(ds)
    for d,z in zip(ds,out):
        r=evaluate(d);x=[[str(Fraction(r[k])) for k in METRICS]]+[[str(Fraction(r[g][k])) for k in METRICS] for g in ('display','counterfactual_round_first','counterfactual_delta')];assert x==z
    ref,t0=execute('baseline.mjs',[ds[-1]]);new,t1=execute('scale_oracle.mjs',[ds[-1]]);assert ref==new==[out[-1]]
    stable=dict(cases=len(ds),fields=len(ds)*24,max_values=128,exact_sha256=hashlib.sha256(json.dumps(out,separators=(',',':')).encode()).hexdigest(),baseline_max_match=True,mismatches=0,scope='Fixed distinct denominator Node and Python exact arithmetic; timing observations separate, not installed/browser/host speed.')
    return stable,dict(scale_all_seconds=t,baseline_one_max_seconds=t0,candidate_one_max_seconds=t1)
if __name__=='__main__':
    import sys
    a,b=main();print(json.dumps(b if '--timing' in sys.argv else a,sort_keys=True,indent=2))
