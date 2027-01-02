"""Synthetic unchanged panel coverage contract regression report."""
import hashlib,json,re,subprocess,sys,tempfile
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l12/stratified-panel-coverage-contract/coverage_contract.py', 10322, '9a44871ad3fb187998b22fd2058db1fe1be9f3105a44c03f711f74d1daefa34c'), ('portable_lattice/l12/balanced/balanced_panel.py', 10419, 'c88a71e57ecc8321f39381252f5ae81e34e49307958199a4abebdf4562cee2b1'), ('portable_lattice/l12/attrition.py', 4857, '036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'))
MAX_INPUT=2*1024*1024+4096
STATES=('met','not_met','withheld')
PANEL=('eligible_observed','eligible_missing','ineligible','unknown')
O,M,I,U=PANEL
TRANSITIONS={('met','met'):'stable_met',('not_met','not_met'):'stable_not_met',('withheld','withheld'):'stable_withheld',
 ('met','not_met'):'definite_regression',('not_met','met'):'definite_recovery',('met','withheld'):'became_withheld_from_met',('not_met','withheld'):'became_withheld_from_not_met',('withheld','met'):'newly_met',('withheld','not_met'):'newly_not_met'}
class PinError(ValueError):pass
def require(v):
    if not v:raise ValueError('INVALID_PANEL_REPORTING_REGRESSION')
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(canon(v))
def pairs(p):
    d={}
    for k,v in p:require(k not in d);d[k]=v
    return d
def integer(s):require(len(s)<=12 and s!='-0');return int(s)
def bad(_):raise ValueError('INVALID_PANEL_REPORTING_REGRESSION')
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
    p=subprocess.run([sys.executable,'-I','-B',str(root/PINS[0][0])],cwd=root,env={'LC_ALL':'C','TZ':'UTC'},input=raw,capture_output=True,timeout=240)
    require(p.returncode==0 and not p.stderr and len(p.stdout)<=262144 and sha(p.stdout)==side['stdout_sha256'])
    r=json.loads(p.stdout.decode('utf-8','strict'),object_pairs_hook=pairs)
    require(p.stdout==canon(r)+b'\n' and r['request_sha256']==digest(q) and r['schema']=='pocket.lattice.l12.stratified_panel_coverage_contract.v1')
    return r
def ratio(k,n):return Fraction(k,n) if n else None
def rational(v):return None if v is None else dict(numerator=v.numerator,denominator=v.denominator)
def frac(v):return Fraction(v['numerator'],v['denominator'])
def state(v):
    require(type(v) is bool or v is None);return 'withheld' if v is None else 'met' if v else 'not_met'
def disposition(flags):return 'not_met' if 'not_met' in flags else 'withheld' if 'withheld' in flags else 'met'
def matrix():return {a:{b:0 for b in STATES} for a in STATES}
def metric(label,k,n,s):return dict(metric=label,numerator=k,denominator=n,state=s)
def profile(q,r):
    roster,waves,sel,records,strata,contracts=(q[k] for k in ('roster','waves','selected_waves','records','strata','wave_contracts'))
    require(r['roster_count']==len(roster) and r['selected_wave_count']==len(sel) and r['declared_wave_count']==len(waves) and r['record_count']==len(records) and len(r['strata'])==len(strata))
    lookup={(z['id'],z['wave']):O if z['observed'] else M if z['eligible'] else I for z in records};reported={z['id'] for z in records};require(len(lookup)==len(records))
    counts_by_id={pid:0 for pid in roster}
    for z in records:counts_by_id[z['id']]+=1
    out=[]
    for i,(s,v) in enumerate(zip(strata,r['strata']),1):
        ids=[roster[x] for x in s['roster_ordinals']];n=len(ids);never=sum(pid not in reported for pid in ids);nr=sum(counts_by_id[pid] for pid in ids)
        require(v['stratum_ordinal']==i and v['roster_count']==n and v['never_reported_count']==never and v['reported_record_count']==nr)
        vectors=[[lookup.get((pid,w),U) for w in sel] for pid in ids]
        k=sum(U not in seq for seq in vectors);hs=state(Fraction(k,n)>=frac(s['min_complete_known_history_of_roster']) if n else None)
        require(v['complete_known_history_count']==k and v['complete_known_history_rate']==rational(ratio(k,n)) and state(v['complete_known_history_met'])==hs)
        flags=[hs];wr=[]
        require(len(v['waves'])==len(sel))
        for j,(c,z) in enumerate(zip(contracts,v['waves']),1):
            counts={x:sum(hist[j-1]==x for hist in vectors) for x in PANEL}
            e=counts[O]+counts[M];rep=n-counts[U];minimum=c['min_known_eligible_rows'];obs=counts[O]
            rs=state(Fraction(rep,n)>=frac(c['min_reported_of_roster']) if n else None)
            os=state(Fraction(obs,e)>=frac(c['min_observed_of_known_eligible']) if e>=minimum else None)
            reason='zero_known_eligible' if not e else 'below_minimum_known_eligible' if e<minimum else None
            require(z['wave_ordinal']==j and z['states']==counts and z['reported_count']==rep and z['known_eligible_count']==e and z['never_reported_unknown_addition']==never and z['minimum_known_eligible']==minimum)
            require(z['reported_rate']==rational(ratio(rep,n)) and z['observed_rate']==rational(ratio(obs,e)) and state(z['reported_met'])==rs and state(z['observed_met'])==os and z['observation_withheld_reason']==reason)
            flags.extend((rs,os));wr.append(dict(counts=counts,reason=reason,reported=metric('reported',rep,n,rs),observation=metric('observed_of_known_eligible',obs,e,os)))
        disp=disposition(flags);require(v['disposition']==disp)
        out.append(dict(roster=n,never=never,records=nr,history=metric('complete_known_history',k,n,hs),waves=wr,disposition=disp))
    counts={k:sum(s['disposition']==k for s in out) for k in STATES}
    require(counts==r['disposition_counts'] and disposition([s['disposition'] for s in out])==r['overall_disposition'])
    return out
def delta(a,b,m):
    require(a['metric']==b['metric']);x,y=a['state'],b['state'];m[x][y]+=1
    l,n=a['numerator'],a['denominator'];r,d=b['numerator'],b['denominator'];p,q=ratio(l,n),ratio(r,d)
    return dict(metric=a['metric'],before_state=x,after_state=y,transition=TRANSITIONS[x,y],before_numerator=l,before_denominator=n,after_numerator=r,after_denominator=d,
         numerator_delta=r-l,denominator_delta=d-n,before_rate=rational(p),after_rate=rational(q),rate_delta=rational(q-p) if p is not None and q is not None else None)
def audit(v):
    exact(v,('before','after','stratum_pairs'));require(len(canon(v))<=MAX_INPUT)
    for k in ('before','after'):
        z=v[k];exact(z,('request','stdout_sha256'));require(type(z['stdout_sha256']) is str and re.fullmatch('[0-9a-f]{64}',z['stdout_sha256']) is not None)
    a,b=v['before']['request'],v['after']['request']
    require(all(canon(a[k])==canon(b[k]) for k in ('waves','selected_waves','wave_contracts')))
    n=len(a['strata']);require(1<=n<=8 and len(b['strata'])==n and type(v['stratum_pairs']) is list and len(v['stratum_pairs'])==n)
    useda=set();usedb=set();rel=[]
    for step in v['stratum_pairs']:
        exact(step,('before_stratum_ordinal','after_stratum_ordinal'));i,j=step['before_stratum_ordinal'],step['after_stratum_ordinal']
        require(type(i) is int and type(j) is int and 1<=i<=n and 1<=j<=n and i not in useda and j not in usedb)
        useda.add(i);usedb.add(j);rel.append((i-1,j-1))
        require(canon(a['strata'][i-1]['min_complete_known_history_of_roster'])==canon(b['strata'][j-1]['min_complete_known_history_of_roster']))
    held=sources()
    with tempfile.TemporaryDirectory(prefix='l12-panel-regression-') as tmp:
        root=Path(tmp)
        for name,buf in held:
            p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(buf)
        ar=actual(root,v['before']);br=actual(root,v['after'])
        for name,buf in held:require((root/name).read_bytes()==buf)
    ap,bp=profile(a,ar),profile(b,br);cm,sm=matrix(),matrix();out=[]
    for ordinal,(i,j) in enumerate(rel,1):
        x,y=ap[i],bp[j];xs,ys=x['disposition'],y['disposition'];sm[xs][ys]+=1
        waves=[]
        for k,(l,r) in enumerate(zip(x['waves'],y['waves']),1):
            counts={s:r['counts'][s]-l['counts'][s] for s in PANEL};require(sum(counts.values())==y['roster']-x['roster'])
            waves.append(dict(wave_ordinal=k,state_count_deltas=counts,before_observation_withheld_reason=l['reason'],after_observation_withheld_reason=r['reason'],
                reported_clause=delta(l['reported'],r['reported'],cm),observation_clause=delta(l['observation'],r['observation'],cm)))
        out.append(dict(pair_ordinal=ordinal,before_roster_count=x['roster'],after_roster_count=y['roster'],roster_count_delta=y['roster']-x['roster'],never_reported_count_delta=y['never']-x['never'],reported_record_count_delta=y['records']-x['records'],before_state=xs,after_state=ys,transition=TRANSITIONS[xs,ys],history_clause=delta(x['history'],y['history'],cm),waves=waves))
    require(sum(sum(v.values()) for v in sm.values())==n and sum(sum(v.values()) for v in cm.values())==n*(1+2*len(a['selected_waves'])))
    xs,ys=ar['overall_disposition'],br['overall_disposition']
    return dict(schema='pocket.lattice.l12.panel_reporting_regression.v1',scope='Independent caller supplied roster strata and unchanged wave contracts only. Descriptive deltas; no actual identity, eligibility, dropout or source chronology inference.',
        request_sha256=digest(v),before_stdout_sha256=v['before']['stdout_sha256'],after_stdout_sha256=v['after']['stdout_sha256'],before_roster_count=ar['roster_count'],after_roster_count=br['roster_count'],
        before_disposition=xs,after_disposition=ys,overall_transition=TRANSITIONS[xs,ys],stratum_transition_matrix=sm,clause_transition_matrix=cm,strata=out,
        cohort_identity_inferred=False,actual_dropout_inferred=False,eligibility_inferred=False,raw_labels_emitted=False,selection_performed=False,authorization_granted=False)
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        v=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=bad,parse_constant=bad)
        b=canon(audit(v))+b'\n';require(len(b)<=262144);sys.stdout.buffer.write(b);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError,RecursionError,OSError,ZeroDivisionError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_PANEL_REPORTING_REGRESSION"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
