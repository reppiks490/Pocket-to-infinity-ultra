"""Fixed synthetic observed-panel delivery and quality evidence reconciliation."""
import hashlib,json,math,re,subprocess,sys,tempfile
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l06/quality-contract-regression/regression.py', 10899, '99ddd7b20335371f1fac6cf922f4456efee7fd7f6b3643e137c9073e98d5e2c7'), ('portable_lattice/l06/ordinal-stratum-quality-contract/quality_contract.py', 8651, '1057879e808120c12310721669582f02d8ec2c05c26c68bf909e534a142c1c37'), ('portable_lattice/l06/missingness.py', 6459, 'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'), ('portable_lattice/l01/schema_drift.py', 6188, 'ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9'), ('portable_lattice/l12/panel-reporting-regression/panel_regression.py', 10956, '6f629d02ac04932add7e34dae451b695c5bedbf7ec73626dbbfe6e2921fdc67f'), ('portable_lattice/l12/stratified-panel-coverage-contract/coverage_contract.py', 10322, '9a44871ad3fb187998b22fd2058db1fe1be9f3105a44c03f711f74d1daefa34c'), ('portable_lattice/l12/balanced/balanced_panel.py', 10419, 'c88a71e57ecc8321f39381252f5ae81e34e49307958199a4abebdf4562cee2b1'), ('portable_lattice/l12/attrition.py', 4857, '036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'))
MAX_CHILD=2*1048576+4096
MAX_INPUT=2*MAX_CHILD+16384
TRANSITIONS={('met','met'):'stable_met',('not_met','not_met'):'stable_not_met',('withheld','withheld'):'stable_withheld',('met','not_met'):'definite_regression',('not_met','met'):'definite_recovery',('met','withheld'):'became_withheld_from_met',('not_met','withheld'):'became_withheld_from_not_met',('withheld','met'):'newly_met',('withheld','not_met'):'newly_not_met'}
class PinError(ValueError):pass
def require(v):
    if not v:raise ValueError('INVALID_PANEL_DELIVERY_QUALITY')
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(canon(v))
def pairs(p):
    d={}
    for k,v in p:require(k not in d);d[k]=v
    return d
def integer(s):require(len(s)<=17 and s!='-0');return int(s)
def real(s):require(len(s)<=512);v=float(s);require(math.isfinite(v));return v
def bad(_):raise ValueError('INVALID_PANEL_DELIVERY_QUALITY')
def sources():
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        if p.is_symlink():raise PinError()
        try:
            with p.open('rb') as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        held.append((rel,b))
    return held
def actual(root,side,which):
    exact(side,('request','stdout_sha256'));require(type(side['stdout_sha256']) is str and re.fullmatch('[0-9a-f]{64}',side['stdout_sha256']) is not None)
    raw=canon(side['request']);require(len(raw)<=MAX_CHILD)
    rel=PINS[0 if which=='quality' else 4][0]
    p=subprocess.run([sys.executable,'-I','-B',str(root/rel)],cwd=root,env={'LC_ALL':'C','TZ':'UTC'},input=raw,capture_output=True,timeout=600)
    require(p.returncode==0 and not p.stderr and len(p.stdout)<=262144 and sha(p.stdout)==side['stdout_sha256'])
    v=json.loads(p.stdout.decode('utf-8','strict'),object_pairs_hook=pairs)
    schema='pocket.lattice.l06.quality_contract_regression.v1' if which=='quality' else 'pocket.lattice.l12.panel_reporting_regression.v1'
    require(p.stdout==canon(v)+b'\n' and v['schema']==schema and v['request_sha256']==sha(raw))
    return v
def fraction(k,n):return Fraction(k,n) if n else None
def rat(v):return None if v is None else dict(numerator=v.numerator,denominator=v.denominator)
def frac(v):
    exact(v,('numerator','denominator'));a,b=v['numerator'],v['denominator'];require(type(a) is int and type(b) is int and 0<=a<=b<=10**9 and b>0);return Fraction(a,b)
def state(v):return 'withheld' if v is None else 'met' if v else 'not_met'
def disposition(states):return 'not_met' if 'not_met' in states else 'withheld' if 'withheld' in states else 'met'
def contract(v):
    exact(v,('min_observed_count','min_delivered_rows','min_delivery_of_observed','min_joint_conforming_of_observed'))
    for k in ('min_observed_count','min_delivered_rows'):require(type(v[k]) is int and 1<=v[k]<=256)
    return frac(v['min_delivery_of_observed']),frac(v['min_joint_conforming_of_observed'])
def qualify(e,o,d,k,qstate,pstate,c,delivery_min,quality_min):
    require(0<=k<=d<=o<=e<=256)
    ceiling=k+o-d
    low=fraction(k,o);high=fraction(ceiling,o);cov=fraction(d,o)
    obs_reason='zero_observed' if not o else 'below_minimum_observed' if o<c['min_observed_count'] else None
    del_reason=obs_reason
    qual_reason=obs_reason or ('zero_delivered' if not d else 'below_minimum_delivered' if d<c['min_delivered_rows'] else None)
    ds='withheld' if del_reason else 'met' if cov>=delivery_min else 'not_met'
    if qual_reason:qs='withheld'
    elif low>=quality_min:qs='met'
    elif high<quality_min:qs='not_met'
    else:qs='withheld';qual_reason='unreceived_quality_unknown'
    return dict(known_eligible=e,observed=o,delivered=d,joint_conforming=k,unreceived_observed=o-d,delivered_nonconforming=d-k,quality_lower_count=k,quality_ceiling_count=ceiling,
        observed_of_known_eligible=rat(fraction(o,e)),delivered_of_observed=rat(cov),conditional_quality=rat(fraction(k,d)),verified_quality_lower=rat(low),verified_quality_ceiling=rat(high),
        original_quality_joint_state=qstate,original_panel_observation_state=pstate,delivery_state=ds,quality_state=qs,delivery_withheld_reason=del_reason,quality_withheld_reason=qual_reason)
def side_counts(label,q,p,qr,pr,mapping,links,windex,c,dmin,qmin):
    a=q[label]['request'];b=p[label]['request'];rows=a['rows'];roster=b['roster'];wave=b['selected_waves'][windex]
    records={(z['id'],z['wave']):z for z in b['records']};require(len(records)==len(b['records']))
    require(type(links) is list and len(links)==len(rows)<=256)
    # Explicit ordinal link only within each independent supplied side.
    flat_group={};panel_group={};plans=[]
    for k,(qi,pi) in enumerate(mapping):
        qs=q['stratum_pairs'][qi][label+'_stratum_ordinal']-1;ps=p['stratum_pairs'][pi][label+'_stratum_ordinal']-1
        qspec=a['strata'][qs];pspec=b['strata'][ps];flat=qspec['row_ordinals'];people=pspec['roster_ordinals']
        for j in flat:require(j not in flat_group);flat_group[j]=k
        for j in people:require(j not in panel_group);panel_group[j]=k
        plans.append((qspec,pspec,qr['strata'][qi],pr['strata'][pi]))
    require(set(flat_group)==set(range(len(rows))) and set(panel_group)==set(range(len(roster))))
    assigned=set();recipients=set()
    for ln in links:
        exact(ln,('flat_row_ordinal','panel_roster_ordinal'));i,j=ln['flat_row_ordinal'],ln['panel_roster_ordinal']
        require(type(i) is int and type(j) is int and i in flat_group and j in panel_group and i not in assigned and j not in recipients and flat_group[i]==panel_group[j])
        z=records.get((roster[j],wave));require(z is not None and z['eligible'] is True and z['observed'] is True)
        assigned.add(i);recipients.add(j)
    require(assigned==set(range(len(rows))))
    out=[]
    for qspec,pspec,qa,pa in plans:
        flat=qspec['row_ordinals'];group=pspec['roster_ordinals'];d=len(flat);qual=0
        for i in flat:
            row=rows[i];ok=True
            for spec in a['columns']:
                n=spec['name']
                if n not in row or row[n] is None:ok=False;continue
                t={bool:'boolean',int:'integer',float:'real',str:'string'}[type(row[n])]
                if t not in spec['allowed_observed_types']:ok=False
            qual+=ok
        states=dict.fromkeys(('eligible_observed','eligible_missing','ineligible','unknown'),0)
        for j in group:
            z=records.get((roster[j],wave))
            st='unknown' if z is None else 'eligible_observed' if z['observed'] else 'eligible_missing' if z['eligible'] else 'ineligible';states[st]+=1
        o=states['eligible_observed'];e=o+states['eligible_missing']
        qstate=state(Fraction(qual,d)>=frac(qspec['min_joint_conforming_fraction']) if d>=qspec['min_rows'] else None)
        ps=b['wave_contracts'][windex];pstate=state(Fraction(o,e)>=frac(ps['min_observed_of_known_eligible']) if e>=ps['min_known_eligible_rows'] else None)
        joint=qa['joint_clause'];ob=pa['waves'][windex]['observation_clause']
        require((joint[label+'_numerator'],joint[label+'_denominator'],joint[label+'_state'])==(qual,d,qstate))
        require((ob[label+'_numerator'],ob[label+'_denominator'],ob[label+'_state'])==(o,e,pstate))
        require(sum(j in recipients for j in group)==d)
        out.append(qualify(e,o,d,qual,qstate,pstate,c,dmin,qmin))
    require(sum(x['delivered'] for x in out)==len(rows))
    return out
def audit(v):
    exact(v,('quality','panel','selected_wave_ordinal','pair_map','before_links','after_links','contract'));require(len(canon(v))<=MAX_INPUT)
    c=v['contract'];dmin,qmin=contract(c)
    q,p=v['quality']['request'],v['panel']['request'];w=v['selected_wave_ordinal']
    require(type(w) is int and 1<=w<=len(p['before']['request']['selected_waves']))
    n=len(q['stratum_pairs']);require(1<=n<=8 and len(p['stratum_pairs'])==n and type(v['pair_map']) is list and len(v['pair_map'])==n)
    mapping=[];usedq=set();usedp=set()
    for m in v['pair_map']:
        exact(m,('quality_pair_ordinal','panel_pair_ordinal'));i,j=m['quality_pair_ordinal'],m['panel_pair_ordinal']
        require(type(i) is int and type(j) is int and 1<=i<=n and 1<=j<=n and i not in usedq and j not in usedp);usedq.add(i);usedp.add(j);mapping.append((i-1,j-1))
    held=sources()
    with tempfile.TemporaryDirectory(prefix='l06-delivery-fixed-') as tmp:
        root=Path(tmp)
        for rel,buf in held:
            f=root/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(buf)
        qr=actual(root,v['quality'],'quality');pr=actual(root,v['panel'],'panel')
        for rel,buf in held:require((root/rel).read_bytes()==buf)
    require(len(qr['strata'])==len(pr['strata'])==n)
    a=side_counts('before',q,p,qr,pr,mapping,v['before_links'],w-1,c,dmin,qmin);b=side_counts('after',q,p,qr,pr,mapping,v['after_links'],w-1,c,dmin,qmin)
    out=[]
    keys=('known_eligible','observed','delivered','joint_conforming','unreceived_observed','delivered_nonconforming','quality_lower_count','quality_ceiling_count')
    rates=('observed_of_known_eligible','delivered_of_observed','conditional_quality','verified_quality_lower','verified_quality_ceiling')
    for i,(x,y) in enumerate(zip(a,b),1):
        changes={name:rat(frac(y[name])-frac(x[name])) if x[name] is not None and y[name] is not None else None for name in rates}
        out.append(dict(pair_ordinal=i,before=x,after=y,count_deltas={key:y[key]-x[key] for key in keys},rate_deltas=changes,
           delivery_transition=TRANSITIONS[x['delivery_state'],y['delivery_state']],quality_transition=TRANSITIONS[x['quality_state'],y['quality_state']]))
    aa=disposition([x[k] for x in a for k in ('delivery_state','quality_state')]);bb=disposition([x[k] for x in b for k in ('delivery_state','quality_state')])
    return dict(schema='pocket.lattice.l06.panel_observed_delivery_quality.v1',scope='Synthetic explicit same-side observed roster ordinal links and supplied flat row quality only. Unreceived observed-member quality unknown; conservative bound, no identity match, actual cohort change or population inference.',
     request_sha256=digest(v),quality_stdout_sha256=v['quality']['stdout_sha256'],panel_stdout_sha256=v['panel']['stdout_sha256'],selected_wave_ordinal=w,pairs=out,
     before_disposition=aa,after_disposition=bb,overall_transition=TRANSITIONS[aa,bb],inferred_record_identity=False,inferred_unreceived_quality=False,population_inference_performed=False,raw_names_or_values_emitted=False,authorization_granted=False,selection_performed=False)
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        v=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=real,parse_constant=bad)
        b=canon(audit(v))+b'\n';require(len(b)<=262144);sys.stdout.buffer.write(b);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError,RecursionError,OSError,ZeroDivisionError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_PANEL_DELIVERY_QUALITY"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
