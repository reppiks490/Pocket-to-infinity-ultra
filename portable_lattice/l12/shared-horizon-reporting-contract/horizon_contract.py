"""Fixed synthetic same-roster overlapping reporting-horizon contract."""
import hashlib,json,re,subprocess,sys,tempfile
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l12/stratified-panel-coverage-contract/coverage_contract.py', 10322, '9a44871ad3fb187998b22fd2058db1fe1be9f3105a44c03f711f74d1daefa34c'), ('portable_lattice/l12/balanced/balanced_panel.py', 10419, 'c88a71e57ecc8321f39381252f5ae81e34e49307958199a4abebdf4562cee2b1'), ('portable_lattice/l12/attrition.py', 4857, '036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'))
MAX_INPUT=2*1048576+4096
STATES=('all_observed','complete_known_not_all_observed','unknown_in_history')
PANEL=('eligible_observed','eligible_missing','ineligible','unknown')
O,M,I,U=PANEL
class PinError(ValueError):pass
def require(v):
    if not v:raise ValueError('INVALID_SHARED_HORIZON_CONTRACT')
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return sha(canon(v))
def pairs(p):
    d={}
    for k,v in p:require(k not in d);d[k]=v
    return d
def integer(s):require(len(s)<=12 and s!='-0');return int(s)
def bad(_):raise ValueError('INVALID_SHARED_HORIZON_CONTRACT')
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
    q=side['request'];raw=canon(q);require(len(raw)<=1048576)
    p=subprocess.run([sys.executable,'-I','-B',str(root/PINS[0][0])],cwd=root,env={'LC_ALL':'C','TZ':'UTC'},input=raw,capture_output=True,timeout=240)
    require(p.returncode==0 and not p.stderr and len(p.stdout)<=262144 and sha(p.stdout)==side['stdout_sha256'])
    v=json.loads(p.stdout.decode('utf-8','strict'),object_pairs_hook=pairs);require(p.stdout==canon(v)+b'\n' and v['schema']=='pocket.lattice.l12.stratified_panel_coverage_contract.v1' and v['request_sha256']==sha(raw))
    return v
def frac(v):
    exact(v,('numerator','denominator'));a,b=v['numerator'],v['denominator'];require(type(a) is int and type(b) is int and 0<=a<=b<=10**9 and b>0);return Fraction(a,b)
def rat(k,n):
    if not n:return None
    f=Fraction(k,n);return dict(numerator=f.numerator,denominator=f.denominator)
def classify(states):
    require(bool(states))
    return STATES[0] if all(s==O for s in states) else STATES[2] if U in states else STATES[1]
def scope(people,waves,rd):
    if not waves:return None
    k=o=0
    for pid in people:
        s=classify([rd.get((pid,w),U) for w in waves]);k+=s!=STATES[2];o+=s==STATES[0]
    return dict(wave_count=len(waves),known_count=k,observed_count=o,known_fraction=rat(k,len(people)),observed_fraction=rat(o,len(people)))
def check_n(q,receipt,people,rd,ordinal,history,records):
    selected=q['selected_waves'];n=len(people);spec=q['strata'][ordinal-1];sub=set(people);never=sum(not any(p==pid for p,w in rd) for pid in people)
    v=receipt['strata'][ordinal-1]
    require(v['stratum_ordinal']==ordinal and v['roster_count']==n and v['never_reported_count']==never and v['reported_record_count']==sum(z['id'] in sub for z in records))
    hm=Fraction(history,n)>=frac(spec['min_complete_known_history_of_roster']) if n else None
    require(v['complete_known_history_count']==history and v['complete_known_history_rate']==rat(history,n) and v['complete_known_history_met'] is hm)
    require(len(v['waves'])==len(selected))
    for i,(w,c,z) in enumerate(zip(selected,q['wave_contracts'],v['waves']),1):
        counts={s:sum(rd.get((pid,w),U)==s for pid in people) for s in PANEL};rep=n-counts[U];e=counts[O]+counts[M]
        rm=Fraction(rep,n)>=frac(c['min_reported_of_roster']) if n else None
        om=Fraction(counts[O],e)>=frac(c['min_observed_of_known_eligible']) if e>=c['min_known_eligible_rows'] else None
        why='zero_known_eligible' if not e else 'below_minimum_known_eligible' if e<c['min_known_eligible_rows'] else None
        require(z['wave_ordinal']==i and z['states']==counts and z['reported_count']==rep and z['known_eligible_count']==e and z['reported_rate']==rat(rep,n) and z['observed_rate']==rat(counts[O],e) and z['reported_met'] is rm and z['observed_met'] is om and z['observation_withheld_reason']==why and z['never_reported_unknown_addition']==never)
    return hm
def audit(v):
    exact(v,('left','right','contract'));require(len(canon(v))<=MAX_INPUT)
    for k in ('left','right'):
        z=v[k];exact(z,('request','stdout_sha256'));require(type(z['stdout_sha256']) is str and re.fullmatch('[0-9a-f]{64}',z['stdout_sha256']) is not None)
    c=v['contract'];exact(c,('min_joint_known_count','min_joint_known_of_roster','min_joint_all_observed_of_joint_known'))
    floor=c['min_joint_known_count'];require(type(floor) is int and 1<=floor<=256);km=frac(c['min_joint_known_of_roster']);om=frac(c['min_joint_all_observed_of_joint_known'])
    a,b=v['left']['request'],v['right']['request'];require(all(canon(a[k])==canon(b[k]) for k in ('roster','waves','records','strata')))
    L,R=a['selected_waves'],b['selected_waves'];require(type(L) is list and type(R) is list and 1<=len(L)<=8 and 1<=len(R)<=8 and canon(L)!=canon(R))
    common=[x for x in L if x in R];exl=[x for x in L if x not in R];exr=[x for x in R if x not in L];union=[x for x in a['waves'] if x in L or x in R]
    require(len(union)<=16)
    lp={z['wave']:z for z in a['wave_contracts']};rp={z['wave']:z for z in b['wave_contracts']}
    require(all(canon(lp[x])==canon(rp[x]) for x in common))
    held=sources()
    with tempfile.TemporaryDirectory(prefix='l12-horizon-fixed-') as tmp:
        root=Path(tmp)
        for rel,buf in held:
            f=root/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(buf)
        ar=actual(root,v['left']);br=actual(root,v['right'])
        for rel,buf in held:require((root/rel).read_bytes()==buf)
    roster=a['roster'];records=a['records'];rd={(r['id'],r['wave']):O if r['observed'] else M if r['eligible'] else I for r in records}
    require(len(rd)==len(records) and len(ar['strata'])==len(br['strata'])==len(a['strata']) and ar['roster_count']==br['roster_count']==len(roster))
    out=[]
    for i,stratum in enumerate(a['strata'],1):
        people=[roster[x] for x in stratum['roster_ordinals']];n=len(people);m={s:dict.fromkeys(STATES,0) for s in STATES}
        for pid in people:
            x=classify([rd.get((pid,w),U) for w in L]);y=classify([rd.get((pid,w),U) for w in R]);m[x][y]+=1
        require(sum(sum(v.values()) for v in m.values())==n)
        lk=sum(m[x][y] for x in STATES[:2] for y in STATES);rk=sum(m[x][y] for x in STATES for y in STATES[:2])
        lo=sum(m[STATES[0]].values());ro=sum(m[x][STATES[0]] for x in STATES)
        j=sum(m[x][y] for x in STATES[:2] for y in STATES[:2]);o=m[STATES[0]][STATES[0]]
        combined=scope(people,union,rd);left=scope(people,L,rd);right=scope(people,R,rd)
        require((j,o)==(combined['known_count'],combined['observed_count']) and (lk,lo)==(left['known_count'],left['observed_count']) and (rk,ro)==(right['known_count'],right['observed_count']))
        lhm=check_n(a,ar,people,rd,i,lk,records);rhm=check_n(b,br,people,rd,i,rk,records)
        known_met=Fraction(j,n)>=km if n else None;obs_met=Fraction(o,j)>=om if j>=floor else None
        reason='zero_joint_known' if not j else 'below_minimum_joint_known' if j<floor else None
        flags=(known_met,obs_met);disp='not_met' if False in flags else 'withheld' if None in flags else 'met'
        out.append(dict(stratum_ordinal=i,roster_count=n,history_matrix=m,left_known_count=lk,right_known_count=rk,left_all_observed_count=lo,right_all_observed_count=ro,
            original_left_history_met=lhm,original_right_history_met=rhm,joint_known_count=j,joint_all_observed_count=o,joint_known_fraction=rat(j,n),joint_all_observed_of_joint_known=rat(o,j),
            joint_known_met=known_met,joint_all_observed_met=obs_met,joint_all_observed_withheld_reason=reason,
            overlap=scope(people,common,rd),left_exclusive=scope(people,exl,rd),right_exclusive=scope(people,exr,rd),disposition=disp))
    require(sum(s['roster_count'] for s in out)==len(roster))
    counts={s:sum(x['disposition']==s for x in out) for s in ('met','not_met','withheld')}
    overall='not_met' if counts['not_met'] else 'withheld' if counts['withheld'] else 'met'
    return dict(schema='pocket.lattice.l12.shared_horizon_reporting_contract.v1',scope='Synthetic explicit same supplied roster and distinct caller horizon selections; complete known histories include I/M, not an eligibility or population rate. No inferred cohort or dropout.',
        request_sha256=digest(v),left_stdout_sha256=v['left']['stdout_sha256'],right_stdout_sha256=v['right']['stdout_sha256'],left_wave_count=len(L),right_wave_count=len(R),overlap_wave_count=len(common),union_wave_count=len(union),strata=out,disposition_counts=counts,overall_disposition=overall,
        identity_inferred=False,eligibility_inferred=False,dropout_inferred=False,raw_labels_emitted=False,selection_performed=False,authorization_granted=False)
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT);v=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=bad,parse_constant=bad)
        b=canon(audit(v))+b'\n';require(len(b)<=262144);sys.stdout.buffer.write(b);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError,RecursionError,OSError,ZeroDivisionError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_SHARED_HORIZON_CONTRACT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
