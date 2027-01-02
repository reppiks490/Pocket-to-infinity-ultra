"""Compare two declared cardinality windows of the same hypothetical survey model."""
import collections
from fractions import Fraction
import hashlib
import itertools
import json
import operator
from pathlib import Path
import re
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ('portable_lattice/l10/conditional-rate-support/conditional_support.py',9588,'cce72e6feb7c4c9ca2db5a466c5ca50d4fbb6c350e2a2c6f73915d0c1844a09f'),
 ('portable_lattice/l10/eligibility-count-profile/profile.py',9012,'b5dd6addefe0d419b379c92e7f0bea6ebf10ab367919ad627e1188143f6e0783'),
 ('portable_lattice/l10/one-bit-sensitivity/sensitivity.py',12398,'ba3f0ae9f429ec146fac2ba196c8edc0b69f3c1a6dc53782dbff071a59a8056c'),
 ('portable_lattice/l10/bounds/eligibility_bounds.py',5831,'cb301dbca836d3400b0cd1126a0c5ea8de277a681de68089f2832dd82950e4f8'),
 ('portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py',8236,'eb9037cbdd40d1346bb7a0df74d79064eeb4a12416a33021b2ccc5f13413667b'),
 ('portable_lattice/l10/joint-feasibility/joint_feasibility.py',10217,'e3f2376b9b06db85822ae390b4175057bd04f25b3f7bf05b3ee93bdb2a9d9f05'),
 ('portable_lattice/l10/multi-metric-joint/multi_metric.py',11602,'4ecabdaa7bde3d810e5da1006733dec812662138d49ed447b21742d09fd0c80b'),
 ('portable_lattice/l10/survey_flow.py',6051,'de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d'),
)
MAX_WIRE=2102272
ERROR=b'{"error":"INVALID_INPUT"}\n'
COORDS=('before_rate','after_rate','change')
OPS={'<':operator.lt,'<=':operator.le,'==':operator.eq,'>=':operator.ge,'>':operator.gt}
METRICS={'eligible_complete':(False,False),'invited_eligible_complete':(True,False),'eligible_nonexcluded_recorded_response':(False,True),'invited_eligible_nonexcluded_recorded_response':(True,True)}
LABELS=('pass','fail','undefined')
def check(v):
    if not v:raise ValueError('invalid conditional turnover')
def exact(v,ks):check(type(v) is dict and set(v)==set(ks))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(v):check(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None);return v
def obj(values):
    d={}
    for k,v in values:check(k not in d);d[k]=v
    return d
def integer(s):check(s in tuple(str(i) for i in range(13)));return int(s)
def bad(_):raise ValueError('integer condition metadata only')
def decode(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=obj,parse_int=integer,parse_float=bad,parse_constant=bad)
def actual(old,new,op,np):
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel;check(not p.is_symlink() and not p.parent.is_symlink())
        with p.open('rb') as f:b=f.read(n+1)
        check(len(b)==n and sha(b)==h);held.append((rel,b))
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        for rel,b in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        # One literal G entrypoint, exactly two requests.
        def call(q,digest):
            raw=canon(q);check(len(raw)<=1048576+2048)
            r=subprocess.run([sys.executable,'-I','-B',str(root/PINS[0][0])],input=raw,capture_output=True,timeout=120,cwd=td,env={'PATH':'/usr/bin:/bin','LC_ALL':'C','TZ':'UTC'})
            check(r.returncode==0 and not r.stderr and len(r.stdout)<=1048576 and sha(r.stdout)==digest)
            v=json.loads(r.stdout);check(canon(v)+b'\n'==r.stdout);return v
        return call(old,op),call(new,np)

def subset(group):
    x=sorted(group)
    return [frozenset(y) for k in range(len(x)+1) for y in itertools.combinations(x,k)]
def accumulator():
    return dict(n=0,strata=set(),joint=collections.Counter(),coordinates=[[[] for _ in COORDS] for _ in range(2)],pairs=collections.Counter())
def update(acc,k,rates,label,pair):
    acc['n']+=1;acc['strata'].add(k);acc['joint'][label]+=1
    for j,row in enumerate(rates):
        for i,x in enumerate(row):
            if x is not None:acc['coordinates'][j][i].append(x)
    if pair is not None:acc['pairs'][pair]+=1

def summarize(acc,metric_names,full):
    n=acc['n'];pairs=acc['pairs'];joint=acc['joint'];jd=sum(pairs.values());ju=joint['undefined']
    check(jd==joint['pass']+joint['fail'] and n==jd+ju)
    ms=[]
    for j,m in enumerate(metric_names):
        co={}
        for i,k in enumerate(COORDS):
            v=acc['coordinates'][j][i]
            co[k]=dict(defined_assignment_count=len(v),undefined_assignment_count=n-len(v),distinct_defined_values=len(set(v)),minimum=str(min(v)) if v else None,maximum=str(max(v)) if v else None)
        ms.append(dict(metric=m,coordinates=co))
    marg=[len({t[i] for t in pairs}) for i in range(2)];cart=marg[0]*marg[1]
    return dict(full_assignment_count=full,conditional_assignment_count=n,conditional_stratum_count=len(acc['strata']),
       conditional_joint_counts={k:joint[k] for k in LABELS},joint_defined_assignment_count=jd,joint_undefined_assignment_count=ju,
       status='empty_condition' if not n else 'joint_undefined_only' if not jd else 'partial_joint_defined' if ju else 'joint_defined',
       metric_support=ms,joint_change_support=dict(distinct_joint_tuples=len(pairs),joint_defined_marginal_support_counts=marg,marginal_cartesian_tuple_count=cart,unattainable_cartesian_tuple_count=cart-len(pairs)))

def compute(spec,metrics,limits):
    shared=set(spec['shared_unknown_ids']);unknown=[];known=[];invited=[];complete=[];recorded=[]
    for wave in spec['waves']:
        rows=wave['records']
        unknown.append({r['id'] for r in rows if r['eligibility']=='unknown'})
        known.append({r['id'] for r in rows if r['eligibility']=='eligible'})
        invited.append({r['id'] for r in rows if r['invited']})
        complete.append({r['id'] for r in rows if r['invited'] and r['response_status']=='complete'})
        recorded.append({r['id'] for r in rows if r['invited'] and r['response_status'] in ('complete','partial')})
    check(shared<=unknown[0] and shared<=unknown[1])
    groups=(shared,unknown[0]-shared,unknown[1]-shared);nvars=sum(map(len,groups));check(nvars<=12)
    full=1<<nvars;acc=[accumulator(),accumulator()]
    categories=('common','old_only','new_only','neither')
    counts=collections.Counter();defined=collections.Counter();undefined=collections.Counter();passes=collections.Counter();fails=collections.Counter()
    for s,a,b in itertools.product(*(subset(v) for v in groups)):
        k=(len(s),len(a),len(b));eligible=(known[0]|s|a,known[1]|s|b)
        selected=[all(l['minimum']<=n<=l['maximum'] for l,n in zip(window,k)) for window in limits]
        code=categories[0 if selected[0] and selected[1] else 1 if selected[0] else 2 if selected[1] else 3];counts[code]+=1
        if not any(selected):continue
        rates=[];flags=[];changes=[]
        for m in metrics:
            inv,part=METRICS[m['metric']];response=recorded if part else complete
            rs=[]
            for w,e in enumerate(eligible):
                den=e&invited[w] if inv else e;rs.append(Fraction(len(den&response[w]),len(den)) if den else None)
            delta=rs[1]-rs[0] if None not in rs else None;rs.append(delta);changes.append(delta);rates.append(rs)
            if delta is None:flags.append(None)
            else:
                values=dict(zip(COORDS,rs))
                flags.append(all(OPS[t['op']](values[t['target']],Fraction(t['value'])) for t in m['constraints']))
        pair=tuple(changes) if None not in changes else None
        label='undefined' if None in flags else 'pass' if all(flags) else 'fail'
        if pair is None:undefined[code]+=1;check(label=='undefined')
        else:
            defined[code]+=1;check(label!='undefined')
            (passes if label=='pass' else fails)[code]+=1
        for i,yes in enumerate(selected):
            if yes:update(acc[i],k,rates,label,pair)
    check(sum(counts.values())==full)
    for c in categories[:3]:check(counts[c]==defined[c]+undefined[c] and defined[c]==passes[c]+fails[c])
    return acc,counts,defined,undefined,passes,fails,full

def audit(q):
    exact(q,('old_request','new_request','old_stdout_sha256','new_stdout_sha256'))
    old,new=q['old_request'],q['new_request'];op=pin(q['old_stdout_sha256']);np=pin(q['new_stdout_sha256'])
    for z in (old,new):
        exact(z,('profile_request','profile_stdout_sha256','eligibility_count_intervals'));check(type(z['eligibility_count_intervals']) is list and len(z['eligibility_count_intervals'])==3)
        for t in z['eligibility_count_intervals']:
            exact(t,('minimum','maximum'));check(type(t['minimum']) is int and type(t['maximum']) is int and 0<=t['minimum']<=t['maximum']<=12)
    # Exact same complete model, ordered metric groups, constraints,
    # all nested receipt pins; ONLY count intervals may differ.
    check(canon(old['profile_request'])==canon(new['profile_request']) and old['profile_stdout_sha256']==new['profile_stdout_sha256'])
    observed=actual(old,new,op,np)
    model=old['profile_request']['joint_request'];metric_names=[m['metric'] for m in model['metrics']]
    acc,counts,defined,undefined,passes,fails,full=compute(model['coupled_request'],model['metrics'],[old['eligibility_count_intervals'],new['eligibility_count_intervals']])
    summaries=[]
    for i,(v,z) in enumerate(zip(observed,(old,new))):
        check(v['schema']=='pocket.lattice.l10.conditional_rate_support.v1' and v['request_sha256']==sha(canon(z)) and v['profile_stdout_sha256']==z['profile_stdout_sha256'])
        check(v['eligibility_count_intervals']==z['eligibility_count_intervals'] and v['eligibility_count_order']==['shared','before_occurrence','after_occurrence'])
        check(all(v[k] is False for k in ('actual_eligibility_inferred','assignment_selected','probability_estimated','population_inference_verified')))
        expected=summarize(acc[i],metric_names,full);check(all(v[k]==a for k,a in expected.items()));summaries.append(expected)
    for i,c in enumerate(('old_only','new_only')):
        check(summaries[i]['conditional_assignment_count']==counts['common']+counts[c] and summaries[i]['joint_defined_assignment_count']==defined['common']+defined[c] and summaries[i]['joint_undefined_assignment_count']==undefined['common']+undefined[c])
        check(summaries[i]['conditional_joint_counts']['pass']==passes['common']+passes[c] and summaries[i]['conditional_joint_counts']['fail']==fails['common']+fails[c])
    p1,p2=acc[0]['pairs'],acc[1]['pairs'];common=set(p1)&set(p2);oldonly=set(p1)-set(p2);newonly=set(p2)-set(p1)
    mass=dict(old=sum(p1[k] for k in common),new=sum(p2[k] for k in common))
    check(defined['common']<=min(mass.values()))
    def tri(c):return {k:c[k] for k in ('common','old_only','new_only')}
    return dict(schema='pocket.lattice.l10.conditional_support_turnover.v1',input_sha256=sha(canon(q)),old_stdout_sha256=op,new_stdout_sha256=np,
       full_assignment_count=full,old_status=summaries[0]['status'],new_status=summaries[1]['status'],
       assignment_overlap=tri(counts),outside_both_assignment_count=counts['neither'],joint_defined_assignment_overlap=tri(defined),
       joint_undefined_assignment_overlap=tri(undefined),joint_pass_assignment_overlap=tri(passes),joint_fail_assignment_overlap=tri(fails),
       distinct_joint_change_pair_overlap=dict(common=len(common),old_only=len(oldonly),new_only=len(newonly)),
       assignment_mass_on_common_pairs=mass,assignment_mass_on_side_only_pairs=dict(old=sum(p1[k] for k in oldonly),new=sum(p2[k] for k in newonly)),
       same_assignment_support=not(counts['old_only'] or counts['new_only']),same_joint_pair_support=not(oldonly or newonly),
       scope='Exact anonymous mathematical hypothetical eligibility cardinality condition comparison on one unchanged declared model; no actual eligibility, rate, probabilities or recommendation.',
       actual_eligibility_inferred=False,assignment_selected=False,probability_estimated=False,population_inference_verified=False,rate_values_disclosed=False)
def main():
    try:
        check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE);v=audit(decode(raw));out=canon(v)+b'\n';check(len(out)<=1048576)
    except (ValueError,TypeError,KeyError,UnicodeError,IndexError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=='__main__':raise SystemExit(main())
