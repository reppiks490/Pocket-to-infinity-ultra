"""Exact observed-flow parity on actual Python/Node CLIs plus independent Fraction oracle."""
import hashlib,json,random,subprocess,sys,shutil
from fractions import Fraction
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()
def oracle(rows):
    eligibility=('eligible','ineligible','unknown');statuses=('none','partial','complete','excluded')
    def counts(rs):return {s:sum(r['response_status']==s for r in rs) for s in statuses}
    def reasons(rs):return dict(Counter(r['exclusion_reason'] for r in rs if r['response_status']=='excluded'))
    groups={}
    for e in eligibility:
        group=[r for r in rows if r['eligibility']==e];inv=[r for r in group if r['invited']]
        groups[e]=dict(records=len(group),invited=len(inv),not_invited=len(group)-len(inv),response_status_counts=counts(group),invited_status_counts=counts(inv),exclusion_reason_counts=reasons(group))
    e=groups['eligible'];n=e['records'];i=e['invited'];c=e['invited_status_counts']['complete'];p=e['invited_status_counts']['partial'];x=e['invited_status_counts']['excluded']
    def f(a,b):return {'numerator':a,'denominator':b,'ratio':str(Fraction(a,b)) if b else None}
    inv=sum(r['invited'] for r in rows)
    return dict(schema='pocket.lattice.l10.survey_flow.v1',observation_only=True,total_records=len(rows),total_invited=inv,total_not_invited=len(rows)-inv,eligibility_counts={k:g['records'] for k,g in groups.items()},response_status_counts=counts(rows),by_eligibility=groups,exclusion_reason_counts=reasons(rows),
        fractions=dict(eligible_invited=f(i,n),eligible_complete=f(c,n),invited_eligible_complete=f(c,i),eligible_nonexcluded_recorded_response=f(c+p,n),invited_eligible_nonexcluded_recorded_response=f(c+p,i),invited_eligible_excluded=f(x,i)))
def run():
    p=ROOT/'portable_lattice/l10/survey_flow.py';b=p.read_bytes();assert sha(b)=='de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d' and hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest()=='c04be7d289505f6c86545db117d8557c6eb651fe'
    node=shutil.which('node');assert node
    def call(raw):
        a=subprocess.run([sys.executable,'-I','-B',str(p)],cwd=ROOT,input=raw,capture_output=True,timeout=30)
        z=subprocess.run([node,str(HERE/'cli.mjs')],cwd=ROOT,input=raw,capture_output=True,timeout=30)
        return a,z
    def rec(i,e='eligible',inv=True,s='none',**kw):return dict(id=i,eligibility=e,invited=inv,response_status=s,**kw)
    def raw(rows):return canon(dict(records=rows))
    cases=[raw([]),raw([rec('x','unknown',False,'none',exclusion_reason=None)]),raw([rec('雪'*42+'ab',s='excluded',exclusion_reason='constructor'),rec('😀'*32,'ineligible',True,'complete'),rec('a','eligible',True,'partial')]),raw([rec(str(i),s='complete' if i%3 else 'none') for i in range(5000)]),raw([rec('x',inv=False),rec('y',s='excluded',exclusion_reason='a'*64)])]
    base=raw([rec('exact')]);cases.append(base+b' '*(1048576-len(base)))
    rng=random.Random(10072026)
    for i in range(128):
        rows=[]
        for j in range(rng.randrange(70)):
            e=rng.choice(('eligible','ineligible','unknown'));inv=rng.choice((True,False));s=rng.choice(('none','partial','complete','excluded')) if inv else 'none'
            kw={'exclusion_reason':rng.choice(('review','constructor','not_applicable','a0'))} if s=='excluded' else {'exclusion_reason':None} if rng.randrange(2) else {}
            rows.append(rec(f'synthetic-{i}-{j}-雪',e,inv,s,**kw))
        cases.append(raw(rows))
    receipts=[]
    for i,r in enumerate(cases):
        a,z=call(r);assert a.returncode==z.returncode==0 and not a.stderr and not z.stderr,(i,a.stderr,z.stderr)
        x,y=json.loads(a.stdout),json.loads(z.stdout);assert x==y==oracle(json.loads(r)['records'])
        assert b'synthetic-' not in z.stdout
        receipts.append({'case':i,'input_sha256':sha(r),'python_stdout_sha256':sha(a.stdout),'node_stdout_sha256':sha(z.stdout),'semantic_sha256':sha(canon(y))})
    bad=[b'{"records":[],"records":[]}',b'{"records":[1]}',b'{"records":[{"x":1.0}]}',b'{"records":[NaN]}',b'\xff',b' '*1048577,raw([rec(str(i)) for i in range(5001)]),raw([rec('a'),rec('a')]),raw([rec('a',inv=False,s='complete')]),raw([rec('a',s='excluded',exclusion_reason=None)]),raw([rec('a',s='excluded',exclusion_reason='bad\n')]),raw([rec('a',exclusion_reason='bad')]),raw([rec('雪'*43)]),raw([rec('\ud800')]),raw([rec('a',inv=1)]),raw([rec('a',s='excluded',exclusion_reason='a'*65)]),raw([rec('a','bad')]),raw([rec('a',s='bad')])]
    for r in bad:
        a,z=call(r);assert a.returncode==z.returncode==2 and not a.stdout and not z.stdout and a.stderr.startswith(b'L10 input error:') and z.stderr==b'{"error":{"code":"INVALID_INPUT"}}\n'
    return dict(status='PASS',actual_positive_both_cli_cases=len(cases),generated_cases=128,negative_matching_refusals=len(bad),independent_fraction_count_cases=len(cases),cases=receipts)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,separators=(',',':')))
