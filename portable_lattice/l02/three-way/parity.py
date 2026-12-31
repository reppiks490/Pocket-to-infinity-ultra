"""Actual preview CLI witness with independent typed Counter and pinned CLI checks."""
import hashlib,json,os,pathlib,random,subprocess,sys,unittest
from test_three_way import q,row,enc,cli,validate,counter
HERE=pathlib.Path(__file__).resolve().parent
ROOT=HERE.parents[2]
ENV={'PATH':os.defpath,'PYTHONPATH':str(ROOT),'PYTHONDONTWRITEBYTECODE':'1'}
def sha(b):return hashlib.sha256(b).hexdigest()
def invoke(path,req):
    raw=enc(req)
    p=subprocess.run([sys.executable,'-B',str(path)],input=raw,capture_output=True,cwd=ROOT,env=ENV,timeout=30)
    assert p.returncode==0 and not p.stderr,(p.returncode,p.stderr)
    return json.loads(p.stdout),sha(p.stdout),sha(raw)

def verify_pair(before,after,keys,provided):
    delta,dsha,dreq=invoke(ROOT/'portable_lattice/l02/multiset_delta.py',{'before':before,'after':after,'key_fields':keys})
    outcome,rsha,rreq=invoke(ROOT/'portable_lattice/l02/replay/replay_delta.py',{'before':before,'key_fields':keys,'report':delta})
    assert outcome['request_sha256']==rreq
    assert counter(outcome['target'])==counter(after) and counter(outcome['inverse'])==counter(before)
    assert all(outcome[k]==v for k,v in provided.items())
    return {'delta_stdout_sha256':dsha,'delta_request_sha256':dreq,'replay_stdout_sha256':rsha,'replay_request_sha256':rreq}
def main():
    cases=[];test=unittest.TestCase();rng=random.Random(20270102)
    fixed={
        'disjoint':q([row(1,'a'),row(2,'b')],[row(1,'L'),row(2,'b')],[row(1,'a'),row(2,'R')]),
        'same_duplicate':q([row(1,'a')],[row(1,'a'),row(1,'b'),row(1,'b')],[row(1,'a'),row(1,'b'),row(1,'b')]),
        'conflicting_duplicate':q([row(1,'a'),row(1,'a')],[row(1,'b')],[row(1,'c')]),
        'typed':q([row(x,None) for x in [True,1,1.0,'1',-0.0,0.0]],[row(x,0) if type(x) is bool else row(x,None) for x in [True,1,1.0,'1',-0.0,0.0]],[row(x,1) if type(x) is int else row(x,None) for x in [True,1,1.0,'1',-0.0,0.0]]),
        'empty':q([],[],[]),
        'max_rows':q([],[row(i,0) for i in range(1000)],[])
    }
    for i in range(64):
        pool=[True,False,1,1.0,'1',-0.0,0.0,'μ','😀']
        def make():return [row(rng.choice(pool),rng.choice(pool+[None])) for _ in range(rng.randrange(9))]
        b=make()
        if i%3==0:l=b.copy();r=make()
        elif i%3==1:l=make();r=l.copy()
        else:l=make();r=make()
        fixed[f'generated-{i:03d}']=q(b,l,r)
    root_calls=0;replay_calls=0;group_checks=0;merge_count=0;conflict_count=0
    for i,(label,request) in enumerate(fixed.items()):
        raw=enc(request);p=cli(raw);assert p.returncode==0 and not p.stderr
        out=json.loads(p.stdout);validate(test,request,out);group_checks+=len(out['groups'])
        merge_count+=int(out['merge_available']);conflict_count+=int(not out['merge_available'])
        # Fixed actual producer / replay CLI proof paths for six fixed and 16 generated cases.
        proofs={}
        if i<22:
            for name,src,dest in [('base_to_left','base','left'),('base_to_right','base','right')]:
                proofs[name]=verify_pair(request[src],request[dest],request['key_fields'],out['branch_verification'][name])
            if out['merge_available']:
                for name,src in [('base_to_merged','base'),('left_to_merged','left'),('right_to_merged','right')]:
                    proofs[name]=verify_pair(request[src],out['merged_rows'],request['key_fields'],out['merged_verification'][name])
            root_calls+=len(proofs);replay_calls+=len(proofs)
        cases.append({'case':label,'request_sha256':sha(raw),'stdout_sha256':sha(p.stdout),'merge_available':out['merge_available'],'group_counts':out['group_counts'],'pinned_actual_cli_proofs':proofs})
    positive=q([row(1,0)],[row(1,1)],[row(1,0)])
    p=cli(positive);assert p.returncode==0;out=json.loads(p.stdout)
    validated=dict(positive,expected_receipt=out);p2=cli(validated);assert p2.returncode==0 and p2.stdout==p.stdout
    tampered=dict(out,merged_rows=[row(1,'tampered')])
    invalid=[b'{}',b'\xff',b'{"base":[],"base":[],"left":[],"right":[],"key_fields":["id"]}',
        b'{"base":[{"id":1e999}],"left":[],"right":[],"key_fields":["id"]}',
        enc(dict(positive,expected_receipt=tampered)),enc(dict(positive,expected_receipt=None)),
        enc(q([{'id':None}],[],[])),enc(q([row(1,[])],[],[])),enc(q([],[],[],['id','id'])),
        enc(q([],[row(i,0) for i in range(501)],[row(i,0) for i in range(501,1002)])),
        enc(q([],[row(i,'x'*4096) for i in range(140)],[])),enc(q([row(0,'x'*4096)]*300,[],[]))]
    empty=enc(q([],[],[]));pad=empty+b' '*(4*1024*1024-len(empty));at=cli(pad);assert at.returncode==0 and not at.stderr
    invalid.append(pad+b' ');refusals=[]
    for raw in invalid:
        p=cli(raw);assert p.returncode==2 and not p.stdout and json.loads(p.stderr)['error']['code']=='INVALID_INPUT'
        refusals.append({'request_sha256':sha(raw),'stderr_sha256':sha(p.stderr),'exit':p.returncode})
    return {'schema':'pocket.lattice.l02.three_way_cli_witness.v1','cases':cases,'accepted_oracle_cases':len(cases),
        'merge_available_cases':merge_count,'conflict_withheld_cases':conflict_count,'group_witnesses':group_checks,
        'actual_pinned_compare_cli_calls':root_calls,'actual_pinned_replay_cli_calls':replay_calls,
        'additional_positive_cli_calls':3,'receipt_replay_exact':True,'at_raw_cap_stdout_sha256':sha(at.stdout),
        'refusals':refusals,'scope':'Synthetic fixed local CLI, exact typed Counter and supplied inputs only; no integration or mutation claim.'}
if __name__=='__main__':sys.stdout.buffer.write(enc(main())+b'\n')
