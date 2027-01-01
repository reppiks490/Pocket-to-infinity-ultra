"""Fixed synthetic descriptive roster reporting coverage contract."""
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l12/balanced/balanced_panel.py', 10419, 'c88a71e57ecc8321f39381252f5ae81e34e49307958199a4abebdf4562cee2b1'), ('portable_lattice/l12/attrition.py', 4857, '036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'))
MAX_INPUT=1024*1024
MAX_ROSTER=256
STATES=('eligible_observed','eligible_missing','ineligible','unknown')
O,M,I,U=STATES
class PinError(ValueError):pass
def require(v):
    if not v:raise ValueError('INVALID_PANEL_COVERAGE_CONTRACT')
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def pairs(p):
    out={}
    for k,v in p:require(k not in out);out[k]=v
    return out
def integer(s):require(len(s)<=12 and s!='-0');return int(s)
def bad(_):raise ValueError('INVALID_PANEL_COVERAGE_CONTRACT')
def held_sources():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        if p.is_symlink():raise PinError()
        try:
            with p.open('rb') as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or hashlib.sha256(b).hexdigest()!=h:raise PinError()
        out.append((rel,b))
    return out
def fixed_actual(root,which,q):
    b=canon(q);require(len(b)<=MAX_INPUT)
    if which=='balanced':
        # Exact pristine namespace tree only: original B imports its original
        # attrition module. Ignore Python env/site packages, no pycache.
        cmd=[sys.executable,'-B','-E','-s','-S','-m','portable_lattice.l12.balanced.balanced_panel']
    else:
        require(which=='attrition')
        cmd=[sys.executable,'-I','-B','-S',str(root/PINS[1][0])]
    p=subprocess.run(cmd,cwd=root,env={'LC_ALL':'C.UTF-8','TZ':'UTC'},input=b,capture_output=True,timeout=30)
    require(p.returncode==0 and not p.stderr and len(p.stdout)<=4*1024*1024+1)
    v=json.loads(p.stdout.decode('utf-8','strict'),object_pairs_hook=pairs)
    require(p.stdout==canon(v)+b'\n')
    return v
def label(x):require(type(x) is str and x.strip() and len(x.encode('utf-8','strict'))<=128)
def fraction(v):
    exact(v,('numerator','denominator'));a,b=v['numerator'],v['denominator']
    require(type(a) is int and type(b) is int and 0<=a<=b<=10**9 and b>0);return a,b
def rate(k,n):
    if not n:return None
    f=Fraction(k,n);return dict(numerator=f.numerator,denominator=f.denominator)
def disposition(flags):
    return 'not_met' if False in flags else 'withheld' if None in flags else 'met'
def audit(q):
    exact(q,('roster','waves','selected_waves','records','strata','wave_contracts'));require(len(canon(q))<=MAX_INPUT)
    roster,waves,sel,records,strata,contracts=(q[k] for k in ('roster','waves','selected_waves','records','strata','wave_contracts'))
    require(type(roster) is list and len(roster)<=MAX_ROSTER and type(waves) is list and 1<=len(waves)<=16 and type(sel) is list and 1<=len(sel)<=8)
    for group in (roster,waves,sel):
        for x in group:label(x)
        require(len(set(group))==len(group))
    require(all(w in waves for w in sel) and [waves.index(w) for w in sel]==sorted(waves.index(w) for w in sel))
    require(type(records) is list and len(records)<=4096)
    rd={};by_id={x:[] for x in roster};reported=set()
    for r in records:
        exact(r,('id','wave','eligible','observed'));pid,w=r['id'],r['wave'];label(pid);label(w)
        require(pid in by_id and w in waves and (pid,w) not in rd and type(r['eligible']) is bool and type(r['observed']) is bool and (r['eligible'] or not r['observed']))
        rd[pid,w]=O if r['observed'] else M if r['eligible'] else I;reported.add(pid);by_id[pid].append(r)
    require(type(contracts) is list and len(contracts)==len(sel))
    limits=[]
    for w,c in zip(sel,contracts):
        exact(c,('wave','min_reported_of_roster','min_known_eligible_rows','min_observed_of_known_eligible'));require(c['wave']==w)
        m=c['min_known_eligible_rows'];require(type(m) is int and 1<=m<=MAX_ROSTER)
        limits.append((fraction(c['min_reported_of_roster']),m,fraction(c['min_observed_of_known_eligible'])))
    require(type(strata) is list and 1<=len(strata)<=8)
    assigned=set();plans=[]
    for s in strata:
        exact(s,('roster_ordinals','min_complete_known_history_of_roster'));ords=s['roster_ordinals'];require(type(ords) is list and len(ords)<=len(roster))
        for i in ords:require(type(i) is int and 0<=i<len(roster) and i not in assigned);assigned.add(i)
        plans.append((ords,fraction(s['min_complete_known_history_of_roster'])))
    require(assigned==set(range(len(roster))))
    held=held_sources();out=[]
    with tempfile.TemporaryDirectory(prefix='l12-n-fixed-') as tmp:
        root=Path(tmp)
        for rel,b in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        for ordinal,(ords,history_limit) in enumerate(plans,1):
            ids=[roster[i] for i in ords];sub=[r for pid in ids for r in by_id[pid]];n=len(ids)
            a=fixed_actual(root,'attrition',dict(waves=waves,records=sub))
            b=fixed_actual(root,'balanced',dict(roster=ids,waves=waves,selected_waves=sel,records=sub))
            require(b['schema']=='pocket.lattice.l12b.balanced_panel.v1' and b['declared_waves']==waves and b['selected_waves']==sel and b['l12_full_audit_sha256']==digest(a))
            local_reported={pid for pid in ids if pid in reported};never=n-len(local_reported)
            require(a['counts']['ids']==len(local_reported) and a['counts']['reported_records']==len(sub) and b['counts']['roster']==n and b['counts']['never_reported_ids']==never and b['counts']['reported_records']==len(sub))
            vectors={pid:[rd.get((pid,w),U) for w in sel] for pid in ids}
            actual_vectors={d['id']:d for d in b['id_states']};require(len(actual_vectors)==len(b['id_states'])==n and set(actual_vectors)==set(ids))
            for pid,v in vectors.items():
                x=actual_vectors[pid];require(x['states']==v and x['never_reported']==(pid not in local_reported) and x['all_eligible']==all(s in (O,M) for s in v) and x['all_observed']==all(s==O for s in v))
            complete=sum(U not in v for v in vectors.values())
            require(complete==sum(U not in x['states'] for x in b['id_states']))
            hm=complete*history_limit[1]>=n*history_limit[0] if n else None
            flags=[hm];wave_reports=[]
            root_waves={v['wave']:v for v in a['waves']};b_waves=b['selected_wave_audits'];require(len(b_waves)==len(sel) and [v['wave'] for v in b_waves]==sel)
            for k,(w,(report_limit,minimum,obs_limit),bw) in enumerate(zip(sel,limits,b_waves),1):
                c={s:sum(v[k-1]==s for v in vectors.values()) for s in STATES};ref=dict(c);ref[U]-=never
                e=c[O]+c[M];known=n-c[U]
                require(sum(c.values())==n and ref[U]>=0 and root_waves[w]['counts']==ref and root_waves[w]['eligible_denominator']==e and root_waves[w]['observed_fraction']==dict(numerator=c[O],denominator=e))
                require(bw['counts']==c and bw['l12_reported_counts']==ref and bw['never_reported_unknown_addition']==never and bw['eligible_denominator']==e and bw['observed_fraction']['numerator']==c[O] and bw['observed_fraction']['denominator']==e)
                rm=known*report_limit[1]>=n*report_limit[0] if n else None
                om=c[O]*obs_limit[1]>=e*obs_limit[0] if e>=minimum else None
                flags.extend((rm,om))
                wave_reports.append(dict(wave_ordinal=k,states=c,reported_count=known,known_eligible_count=e,never_reported_unknown_addition=never,
                     reported_rate=rate(known,n),observed_rate=rate(c[O],e),reported_met=rm,observed_met=om,minimum_known_eligible=minimum,
                     observation_withheld_reason='zero_known_eligible' if not e else 'below_minimum_known_eligible' if e<minimum else None))
            out.append(dict(stratum_ordinal=ordinal,roster_count=n,never_reported_count=never,reported_record_count=len(sub),
                balanced_receipt_sha256=digest(b),attrition_receipt_sha256=digest(a),complete_known_history_count=complete,
                complete_known_history_rate=rate(complete,n),complete_known_history_met=hm,waves=wave_reports,disposition=disposition(flags)))
        # Confirm exact checked private source buffers were not modified.
        for rel,b in held:require((root/rel).read_bytes()==b)
    require(sum(s['roster_count'] for s in out)==len(roster) and sum(s['reported_record_count'] for s in out)==len(records))
    counts={v:sum(s['disposition']==v for s in out) for v in ('met','not_met','withheld')}
    overall='not_met' if counts['not_met'] else 'withheld' if counts['withheld'] else 'met'
    return dict(schema='pocket.lattice.l12.stratified_panel_coverage_contract.v1',scope='Observed synthetic supplied roster reporting coverage evidence only; no inferred eligibility, actual dropout, identity, selection, authority or population claim.',
      request_sha256=digest(q),roster_count=len(roster),selected_wave_count=len(sel),declared_wave_count=len(waves),record_count=len(records),strata=out,disposition_counts=counts,overall_disposition=overall,
      inferred_state=False,actual_dropout_inferred=False,raw_labels_emitted=False,population_inference_performed=False,authorization_granted=False,selection_performed=False)
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=bad,parse_constant=bad)
        b=canon(audit(q))+b'\n';require(len(b)<=262144);sys.stdout.buffer.write(b);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_PANEL_COVERAGE_CONTRACT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
