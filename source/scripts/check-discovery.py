"""Replay compact, independently computable cases in Python and the generated Worker."""
import json, math, subprocess,sys
from pathlib import Path
from fractions import Fraction
sys.path.insert(0,"execution-bridge")
from pocket_executor import Executor
from discovery import SPECS

# Exact rational Kalman reference using precision weighting, independent of the gain recurrence.
s,p=Fraction(2),Fraction(2)
states,variances=[float(s)],[float(p)]
for v in (4,5,3,8):
    prior=p+1
    p=1/(1/prior+Fraction(1,2))
    s=p*(s/prior+Fraction(v,2))
    states.append(float(s));variances.append(float(p))

x=[0,0,1,3]
expected={
 "signal.kalman_scalar":{"values":states,"variance":variances},
 "signal.hampel":{"values":[10]*9,"indices":[1,4,5,8]},
 "signal.dtw":{"distance":1},
 "signal.phase_fold":{"values":[2,6,10]},
 "signal.envelope_rms":{"values":[math.sqrt(x/2) for x in (25,16,0,25,169)]},
 "signal.change_points":{"indices":[3,6],"cost":8,"means":[1,7,2]},
 "forecast.croston":{"rate":7/5,"event_size":3.5,"interval":2.5},
 "stats.isotonic":{"values":[1,10/3,10/3,10/3,6,7.5,7.5]},
 "stats.gini":{"gini":sum(abs(i-j) for i in x for j in x)/(2*len(x)*sum(x))},
 "stats.empirical_cdf":{"values":[0,0.25,0.75,0.75,1]},
 "optimize.pareto_front":{"indices":[0,1,4]},
 "data.gap_runs":{"gaps":[[3,3],[5,7],[10,14]],"missing":9},
}
def compare(a,b):
    if isinstance(b,list):
        assert len(a)==len(b)
        for n,m in zip(a,b):compare(n,m)
    elif isinstance(b,dict):
        assert set(a)==set(b)
        for key in b:compare(a[key],b[key])
    else:assert math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-12),(a,b)
def check(receipts):
    assert len(receipts)==len(expected)
    for k,v in expected.items():
        assert receipts[k]["status"]=="EXECUTED",k
        compare(receipts[k]["result"],v)
if __name__=="__main__":
    e=Executor()
    examples=json.load(open("galaxy/examples.json"))
    assert set(e.routes)==set(examples)
    for k,v in examples.items():
        assert e.run(k,v,'plan')['status']=='READY_TO_TEST',k
    check({k:e.run(k,a,'execute') for k,(_,a) in SPECS.items()})
    for k in expected:assert e.run(k,{},'execute')['status']=='REFUSED'
    js="""
    import worker from './dist/server/index.js'
    import fs from 'node:fs'
    let out={}
    async function run(route,a){
       const message={jsonrpc:'2.0',method:'tools/call',id:1,params:{name:'pocket_execution',arguments:{operation:'execute',route,arguments:a}}}
       const request=new Request('https://pocket.test/mcp',{method:'POST',body:JSON.stringify(message),headers:{'content-type':'application/json','oai-authenticated-user-id':'fixture','oai-authenticated-user-email':'fixture@example.test'}})
       const r=await worker.fetch(request,{POCKET_EXECUTION_ENABLED:'true',POCKET_EXECUTION_OWNER_EMAIL:'fixture@example.test'})
       return JSON.parse((await r.json()).result.content[0].text)
    }
    for(const [k,[,a]] of Object.entries(JSON.parse(fs.readFileSync('execution-bridge/discovery.json')))){
       out[k]=await run(k,a)
       if((await run(k,{})).status!=='REFUSED')throw Error(k)
    }
    console.log(JSON.stringify(out))
    """
    check(json.loads(subprocess.check_output(['node','--input-type=module','-e',js])))
    print('Python and Worker reference and rejection controls passed for all 12 new routes. All registered Python example plans validated.')
