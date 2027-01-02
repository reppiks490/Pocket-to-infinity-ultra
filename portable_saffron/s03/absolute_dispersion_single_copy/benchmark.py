"""Fixed reviewed old/new comparison: elapsed isolated process time is observational."""
import json,hashlib,random,time,platform,statistics
from dispersion import evaluate as baseline
from dispersion_fast import evaluate as candidate
def fixtures():
    rng=random.Random(920);full=[f'{rng.randrange(-999999999999,999999999999)}/{rng.randrange(999000000000,999999999999)}' for _ in range(128)]
    return {str(n):dict(values=full[:n]) for n in (16,32,64,128)}
def stable(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def main():
    out={}
    for name,d in fixtures().items():
        ref=baseline(d);assert ref==candidate(d)
        old=[];new=[]
        for i in range(3):
            for fn,samples in ((baseline,old),(candidate,new)) if i%2==0 else ((candidate,new),(baseline,old)):
                t=time.perf_counter_ns();v=fn(d);samples.append(time.perf_counter_ns()-t);assert v==ref
        out[name]=dict(input_sha256=hashlib.sha256(stable(d)).hexdigest(),output_sha256=hashlib.sha256(stable(ref)).hexdigest(),output_bytes=len(stable(ref)),baseline_ms=[round(t/1e6,3) for t in old],candidate_ms=[round(t/1e6,3) for t in new],median_speed_ratio=round(statistics.median(old)/statistics.median(new),3))
    return dict(python=platform.python_version(),platform=platform.system(),cases=out,scope='Fixed abstract arithmetic comparison, local observed timing only, not native/installed performance guarantee.')
if __name__=='__main__':print(json.dumps(main(),indent=2,sort_keys=True))
