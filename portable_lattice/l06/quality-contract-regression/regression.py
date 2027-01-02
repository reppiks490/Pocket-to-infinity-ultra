"""Fixed synthetic unchanged quality-policy regression/evidence report."""
import hashlib,json,math,re,subprocess,sys,tempfile
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l06/ordinal-stratum-quality-contract/quality_contract.py', 8651, '1057879e808120c12310721669582f02d8ec2c05c26c68bf909e534a142c1c37'), ('portable_lattice/l06/missingness.py', 6459, 'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'), ('portable_lattice/l01/schema_drift.py', 6188, 'ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9'))
MAX_INPUT=2*1024*1024+4096
STATES=('met','not_met','withheld')
TYPES=('boolean','integer','real','string')
TRANSITIONS={('met','met'):'stable_met',('not_met','not_met'):'stable_not_met',('withheld','withheld'):'stable_withheld',
 ('met','not_met'):'definite_regression',('not_met','met'):'definite_recovery',('met','withheld'):'became_withheld_from_met',('not_met','withheld'):'became_withheld_from_not_met',('withheld','met'):'newly_met',('withheld','not_met'):'newly_not_met'}
class PinError(ValueError):pass
def require(v):
    if not v:raise ValueError('INVALID_QUALITY_REGRESSION')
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
def bad(_):raise ValueError('INVALID_QUALITY_REGRESSION')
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
def actual(root,side):
    q=side['request'];raw=canon(q);require(len(raw)<=1024*1024)
    p=subprocess.run([sys.executable,'-I','-B',str(root/PINS[0][0])],cwd=root,env={'LC_ALL':'C','TZ':'UTC'},input=raw,capture_output=True,timeout=60)
    require(p.returncode==0 and not p.stderr and len(p.stdout)<=262144 and sha(p.stdout)==side['stdout_sha256'])
    r=json.loads(p.stdout.decode('utf-8','strict'),object_pairs_hook=pairs);require(p.stdout==canon(r)+b'\n' and r['request_sha256']==digest(q) and r['schema']=='pocket.lattice.l06.ordinal_stratum_quality_contract.v1')
    return r
def rate(k,n):return Fraction(k,n) if n else None
def rational(x):return None if x is None else dict(numerator=x.numerator,denominator=x.denominator)
def frac(v):return Fraction(v['numerator'],v['denominator'])
def state(v):
    require(type(v) is bool or v is None)
    return 'withheld' if v is None else 'met' if v else 'not_met'
def disposition(flags):return 'not_met' if 'not_met' in flags else 'withheld' if 'withheld' in flags else 'met'
def matrix():return {a:{b:0 for b in STATES} for a in STATES}
def metric(name,k,n,s):return dict(metric=name,numerator=k,denominator=n,state=s)
def independently_profile(q,r):
    require(len(q['strata'])==len(r['strata'])==r['stratum_count'] and len(q['columns'])==r['column_count'] and len(q['rows'])==r['row_count'])
    profiles=[]
    for i,(spec,observed) in enumerate(zip(q['strata'],r['strata']),1):
        rows=[q['rows'][j] for j in spec['row_ordinals']];n=len(rows);enough=n>=spec['min_rows']
        require(observed['stratum_ordinal']==i and observed['row_count']==n and observed['min_rows']==spec['min_rows'] and observed['sufficient_rows']==enough)
        good=[True]*n;all_seen=[True]*n;columns=[];flags=[]
        require(len(observed['columns'])==len(q['columns']))
        for k,(c,v) in enumerate(zip(q['columns'],observed['columns']),1):
            name=c['name'];a=z=0;types=dict.fromkeys(TYPES,0)
            for j,row in enumerate(rows):
                if name not in row:a+=1;good[j]=all_seen[j]=False
                elif row[name] is None:z+=1;good[j]=all_seen[j]=False
                else:
                    t={bool:'boolean',int:'integer',float:'real',str:'string'}[type(row[name])];types[t]+=1
                    if t not in c['allowed_observed_types']:good[j]=False
            total=sum(types.values());bad=sum(x for t,x in types.items() if t not in c['allowed_observed_types'])
            a_state=state(Fraction(a,n)<=frac(c['max_absent_fraction']) if enough else None);z_state=state(Fraction(z,n)<=frac(c['max_null_fraction']) if enough else None);t_state=state(bad==0 if enough and total else None)
            require(v['column_ordinal']==k and v['absent']==a and v['null']==z and v['observed']==total and v['observed_types']==types and v['disallowed_observed']==bad)
            require(v['absent_rate']==rational(rate(a,n)) and v['null_rate']==rational(rate(z,n)) and v['observed_rate']==rational(rate(total,n)))
            require((state(v['absent_met']),state(v['null_met']),state(v['type_met']))==(a_state,z_state,t_state))
            flags.extend((a_state,z_state,t_state));columns.append(dict(types=types,clauses=[metric('absent',a,n,a_state),metric('null',z,n,z_state),metric('disallowed_observed',bad,total,t_state)]))
        joint=sum(good);j=state(Fraction(joint,n)>=frac(spec['min_joint_conforming_fraction']) if enough else None);flags.append(j)
        require(observed['joint_conforming_rows']==joint and observed['all_observed_rows']==sum(all_seen) and observed['joint_conforming_rate']==rational(rate(joint,n)) and state(observed['joint_conforming_met'])==j)
        disp=disposition(flags);require(disp==observed['disposition'])
        reason=('zero_rows' if not n else 'below_minimum_rows') if not enough else 'no_observed_type_evidence' if disp=='withheld' else None
        require(observed['withheld_reason']==reason)
        profiles.append(dict(rows=n,columns=columns,joint=metric('joint_conforming',joint,n,j),disposition=disp,reason=reason))
    counts={x:sum(s['disposition']==x for s in profiles) for x in STATES}
    require(counts==r['disposition_counts'] and disposition([s['disposition'] for s in profiles])==r['overall_disposition'])
    return profiles
def delta(a,b,m):
    require(a['metric']==b['metric']);x,y=a['state'],b['state'];m[x][y]+=1
    l,n=a['numerator'],a['denominator'];r,d=b['numerator'],b['denominator'];p,q=rate(l,n),rate(r,d)
    return dict(metric=a['metric'],before_state=x,after_state=y,transition=TRANSITIONS[x,y],before_numerator=l,before_denominator=n,after_numerator=r,after_denominator=d,
         numerator_delta=r-l,denominator_delta=d-n,before_rate=rational(p),after_rate=rational(q),rate_delta=rational(q-p) if p is not None and q is not None else None)
def audit(v):
    exact(v,('before','after','stratum_pairs'));require(len(canon(v))<=MAX_INPUT)
    for k in ('before','after'):
        side=v[k];exact(side,('request','stdout_sha256'));require(type(side['stdout_sha256']) is str and re.fullmatch('[0-9a-f]{64}',side['stdout_sha256']) is not None)
    a,b=v['before']['request'],v['after']['request'];require(canon(a['columns'])==canon(b['columns']))
    n=len(a['strata']);require(1<=n<=8 and len(b['strata'])==n and type(v['stratum_pairs']) is list and len(v['stratum_pairs'])==n)
    used_before=set();used_after=set();relation=[]
    for z in v['stratum_pairs']:
        exact(z,('before_stratum_ordinal','after_stratum_ordinal'));i,j=z['before_stratum_ordinal'],z['after_stratum_ordinal']
        require(type(i) is int and type(j) is int and 1<=i<=n and 1<=j<=n and i not in used_before and j not in used_after)
        used_before.add(i);used_after.add(j);relation.append((i-1,j-1))
        p,q=a['strata'][i-1],b['strata'][j-1]
        require(canon({k:p[k] for k in ('min_rows','min_joint_conforming_fraction')})==canon({k:q[k] for k in ('min_rows','min_joint_conforming_fraction')}))
    held=sources()
    with tempfile.TemporaryDirectory(prefix='l06-regression-fixed-') as tmp:
        root=Path(tmp)
        for rel,buf in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(buf)
        ar=actual(root,v['before']);br=actual(root,v['after'])
        for rel,buf in held:require((root/rel).read_bytes()==buf)
    ap,bp=independently_profile(a,ar),independently_profile(b,br);cm,sm=matrix(),matrix();out=[]
    for k,(i,j) in enumerate(relation,1):
        x,y=ap[i],bp[j];xs,ys=x['disposition'],y['disposition'];sm[xs][ys]+=1
        cols=[]
        for h,(ac,bc) in enumerate(zip(x['columns'],y['columns']),1):
            cols.append(dict(column_ordinal=h,observed_type_deltas={t:bc['types'][t]-ac['types'][t] for t in TYPES},clauses=[delta(c,d,cm) for c,d in zip(ac['clauses'],bc['clauses'])]))
        out.append(dict(pair_ordinal=k,before_row_count=x['rows'],after_row_count=y['rows'],row_count_delta=y['rows']-x['rows'],before_state=xs,after_state=ys,transition=TRANSITIONS[xs,ys],before_withheld_reason=x['reason'],after_withheld_reason=y['reason'],columns=cols,joint_clause=delta(x['joint'],y['joint'],cm)))
    require(sum(sum(v.values()) for v in sm.values())==n and sum(sum(v.values()) for v in cm.values())==n*(3*len(a['columns'])+1))
    xs,ys=ar['overall_disposition'],br['overall_disposition']
    return dict(schema='pocket.lattice.l06.quality_contract_regression.v1',scope='Independent supplied snapshots, unchanged caller literal quality policies and explicit paired stratum slots only. No source chronology, row identity, selection, repair or population inference.',
      request_sha256=digest(v),before_stdout_sha256=v['before']['stdout_sha256'],after_stdout_sha256=v['after']['stdout_sha256'],
      before_row_count=ar['row_count'],after_row_count=br['row_count'],before_disposition=xs,after_disposition=ys,overall_transition=TRANSITIONS[xs,ys],
      stratum_transition_matrix=sm,clause_transition_matrix=cm,strata=out,inferred_record_identity=False,actual_source_chronology_verified=False,raw_names_or_values_emitted=False,selection_performed=False,repair_performed=False,authorization_granted=False)
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        v=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=real,parse_constant=bad)
        b=canon(audit(v))+b'\n';require(len(b)<=262144);sys.stdout.buffer.write(b);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError,RecursionError,OSError,ZeroDivisionError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_QUALITY_REGRESSION"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
