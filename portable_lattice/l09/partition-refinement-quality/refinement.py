"""Fixed mathematical reporting-partition refinement audit using actual J."""
import datetime,hashlib,json,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
    ("portable_lattice/l09/window-ledger-quality-contract/quality_contract.py",13213,"8a6168c5cc6db7047db42dfbf3f70b4d222ffc6acbf20804b44ab099c156efd5"),
    ("portable_lattice/l09/window-ledger-transport/transport.py",9458,"61deb0fccbfee2f81320d71a5831b942a1b3582f10135247405777f8da797df6"),
    ("portable_lattice/l03/grid_coverage.py",5739,"eaabd97615949c59808ada2d2c5e8a46a05a9d7432e96376df65b6c9d4696868"),
    ("portable_lattice/l03/range-point-reconciliation/reconcile.py",9532,"d1fe81d98b2c4f14b821a6f9dff42282c036d2e4688bba960ab2a228db820a5a"),
    ("portable_lattice/l03/uncertain-grid/uncertain_grid.py",5617,"a7e58dac28f4e411748331f876db8c039bb73307838145ab890f5ae6e68f3f22"),
    ("portable_lattice/l03/verified-grid-entry/verified_entry.py",2840,"7d95b7733f0fff2569232aa0830ee1cb252928dec30ca9525f479716c8820be8"),
    ("portable_lattice/l09/capacity-envelope/envelope.py",9560,"787855d000eb5aae2b61aef1f2a330a9ea8aa6397724c2bb4cf3898d1d9eeb89"),
    ("portable_lattice/l09/grid-envelope-alignment/grid_envelope_alignment.py",12731,"9e387e51dad3521b2e50b38f471807972b8550658b9e098c8ed9d483bbc5b512"),
    ("portable_lattice/l09/interval_ledger.py",6380,"8df39a633a64d242854058cd0f004b2c0f708e3bd6f6c40b4a55ea3da1b98309"),
    ("portable_lattice/l09/masked-envelope-runs/masked_runs.py",8824,"4fc4d3a2cd171db00f6fc07baa8049bb891ea03eb1341b092004e98a5cec3366"),
    ("portable_lattice/l09/range-qualified-mask-runs/qualified_runs.py",11291,"2305b5271c2fd88131e65a7cc237a53eff562c5edde16e9ce5b78ddce2b2376c"),
    ("portable_lattice/l09/window-qualified-mask-ledger/window_ledger.py",11864,"c19d5945b611d2cff62079f2939cc20bdbd61bdd1615a166373740e7c53b32f5"),
    ("portable_lattice/l14/inert_table.py",6389,"fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a"),
)
J=PINS[0][0];MAX_J=1061888;MAX_IN=2*MAX_J+4096;MAX_OUT=2*1024*1024
REASONS=('qualified','unique_unknown','nonunique_known','nonunique_unknown')
CLAUSES=('minimum_qualified_duration_fraction','minimum_qualified_demand_fraction','maximum_unqualified_duration_seconds','maximum_unqualified_demand_unit_time')
class PinError(ValueError):pass
def check(v):
    if not v:raise ValueError('INVALID_REFINEMENT')
def keys(x,k):check(type(x)is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):check(type(x)is str and re.fullmatch('[0-9a-f]{64}',x) is not None);return x
def integer(s):check(s!='-0' and len(s)<=11);return int(s)
def no(_):raise ValueError('INVALID_REFINEMENT')
def unique(pairs):
    r={}
    for k,v in pairs:check(k not in r);r[k]=v
    return r
def held():
    result=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        try:
            if p.is_symlink() or p.parent.is_symlink():raise PinError()
            with p.open('rb') as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        result.append((rel,b))
    return result
def parts(q,n):
    keys(q,('transport_request','transport_stdout_sha256','expected_units','required_band_ordinals','policy'))
    t=q['transport_request'];keys(t,('ledger_request','ledger_stdout_sha256'));r=t['ledger_request'];keys(r,('qualified_request','qualified_stdout_sha256','windows'))
    for h in (q['transport_stdout_sha256'],t['ledger_stdout_sha256'],r['qualified_stdout_sha256']):digest(h)
    w=r['windows'];check(type(w)is list and 1<=len(w)<=8)
    bounds=[0]
    for x in w:
        keys(x,('start','end'));a,b=x['start'],x['end'];check(type(a)is int and type(b)is int and a==bounds[-1] and a<b<=n);bounds.append(b)
    check(bounds[-1]==n and canon(q['required_band_ordinals'])==canon(list(range(len(w)))))
    return bounds,r['qualified_request'],r['qualified_stdout_sha256']
def validate(q):
    keys(q,('coarse_request','coarse_stdout_sha256','fine_request','fine_stdout_sha256'))
    a,b=q['coarse_request'],q['fine_request'];digest(q['coarse_stdout_sha256']);digest(q['fine_stdout_sha256'])
    h=a['transport_request']['ledger_request']['qualified_request']['masked_runs_request']['alignment_request'];e=h['envelope'];window=e['request']['window']
    check(type(window)is list and len(window)==2 and canon(window[:1])==b'[0]' and type(window[1])is int and 0<window[1]<=2147483647);n=window[1]
    co,qa,ha=parts(a,n);fi,qb,hb=parts(b,n)
    check(canon(qa)==canon(qb) and ha==hb and canon(a['expected_units'])==canon(b['expected_units']) and canon(a['policy'])==canon(b['policy']))
    check(len(fi)>len(co) and set(co)<=set(fi))
    return h,n,co,fi
def actual(q):
    buffers=held();out=[]
    with tempfile.TemporaryDirectory(prefix='l09-reviewed-refinement-') as td:
        root=Path(td)
        for name,b in buffers:
            p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        for side in ('coarse','fine'):
            rq=q[side+'_request'];raw=canon(rq);check(len(raw)<=MAX_J)
            r=subprocess.run([sys.executable,'-I','-B',str(root/J)],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=450)
            check(r.returncode==0 and not r.stderr and len(r.stdout)<=524288 and sha(r.stdout)==q[side+'_stdout_sha256'])
            v=json.loads(r.stdout);check(canon(v)+b'\n'==r.stdout and v['schema']=='pocket.lattice.l09.window_ledger_quality_contract.v1' and v['input_sha256']==sha(raw) and v['transport_request_sha256']==sha(canon(rq['transport_request'])) and v['transport_stdout_sha256']==rq['transport_stdout_sha256'] and v['coverage_partition_conserved'] is True)
            check(all(v[k] is False for k in ('actual_quality_verified','actual_observation_verified','actual_capacity_measured','resource_allocation_performed')));out.append(v)
    return out
def zero():return {k:[0,0] for k in REASONS}
def combine(rows):
    out=zero()
    for x in rows:
        for k in REASONS:
            for i in (0,1):out[k][i]+=x[k][i]
    return out
def seconds(s,start):
    v=datetime.datetime.fromisoformat(s.replace('Z','+00:00'))-start
    check(v.microseconds==0);return v.days*86400+v.seconds
def independent(h,co,fi,n):
    g=h['grid']['request'];e=h['envelope']['request'];step=g['step_seconds'];start=datetime.datetime.fromisoformat(g['start'].replace('Z','+00:00'))
    check(type(step)is int and step>0 and seconds(g['end'],start)==n and (n+step-1)//step<=64)
    hits=Counter(seconds(x,start) for x in g['observations'])
    cuts=set(co)|set(fi)|set(range(0,n,step))
    for x in e['intervals']:
        a,b=max(0,x['start']),min(n,x['end'])
        if a<b:cuts.update((a,b))
    for x in e['schedule']:cuts.update((x['start'],x['end']))
    cuts=sorted(cuts);check(cuts[0]==0 and cuts[-1]==n and len(cuts)<=530)
    out=[zero() for _ in fi[:-1]]
    j=0
    for a,b in zip(cuts,cuts[1:]):
        while a>=fi[j+1]:j+=1
        check(fi[j]<=a<b<=fi[j+1])
        unique=hits[(a//step)*step]==1;caps=[x for x in e['schedule'] if x['start']<=a<x['end']];check(len(caps)<=1)
        label='qualified' if unique and caps else 'unique_unknown' if unique else 'nonunique_known' if caps else 'nonunique_unknown'
        mass=sum(x['weight'] for x in e['intervals'] if x['start']<=a<x['end'])*(b-a)
        out[j][label][0]+=b-a;out[j][label][1]+=mass
    for j,(a,b) in enumerate(zip(fi,fi[1:])):
        check(sum(v[0] for v in out[j].values())==b-a)
        check(sum(v[1] for v in out[j].values())==sum(max(0,min(b,x['end'])-max(a,x['start']))*x['weight'] for x in e['intervals']))
    return out
def summary(g,p,match):
    d=sum(v[0] for v in g.values());m=sum(v[1] for v in g.values());qd,qm=g['qualified'];ud,um=d-qd,m-qm
    fd=Fraction(qd,d) if d else None;fm=Fraction(qm,m) if m else None
    checks={CLAUSES[0]:None if fd is None else fd>=Fraction(p[CLAUSES[0]]),CLAUSES[1]:None if fm is None else fm>=Fraction(p[CLAUSES[1]]),CLAUSES[2]:ud<=p[CLAUSES[2]],CLAUSES[3]:um<=int(p[CLAUSES[3]])} if match else None
    status='unit_mismatch' if not match else 'fail' if False in checks.values() else 'withheld' if None in checks.values() else 'pass'
    return dict(duration_seconds=d,declared_demand_unit_time=str(m),qualified_duration_seconds=qd,qualified_declared_demand_unit_time=str(qm),unqualified_duration_seconds=ud,unqualified_declared_demand_unit_time=str(um),qualified_duration_fraction=None if fd is None else str(fd),qualified_demand_fraction=None if fm is None else str(fm),coverage_reasons={k:dict(duration_seconds=v[0],declared_demand_unit_time=str(v[1])) for k,v in g.items()},checks=checks,status=status)
def contract(rows,match):
    states=[r['status'] for r in rows]
    return 'unit_mismatch' if not match else 'fail' if 'fail' in states else 'withheld' if 'withheld' in states else 'pass'
def audit(q):
    h,n,co,fi=validate(q);reports=actual(q);policy=q['coarse_request']['policy'];match=canon(h['envelope']['units'])==canon(q['coarse_request']['expected_units'])
    fine=independent(h,co,fi,n);groups=[list(range(fi.index(a),fi.index(b))) for a,b in zip(co,co[1:])];check([j for g in groups for j in g]==list(range(len(fine))))
    coarse=[combine(fine[j] for j in g) for g in groups];glob=summary(combine(fine),policy,match);check(glob==summary(combine(coarse),policy,match))
    sides=[]
    for report,sets in zip(reports,(coarse,fine)):
        rows=[dict(band_ordinal=i,required=True,**summary(g,policy,match)) for i,g in enumerate(sets)]
        complement=dict(band_ordinal=-1,required=False,**summary(zero(),policy,match))
        status=contract(rows,match)
        check(report['bands']==rows+[complement] and report['global']==glob and report['units_match'] is match and report['contract_status']==status);sides.append((rows,status))
    cr,cs=sides[0];fr,fs=sides[1];parents=[]
    for i,indices in enumerate(groups):
        parent=cr[i];children=[fr[j] for j in indices];ps=parent['status']
        transitions=None
        if match:
            transitions={k:dict(coarse=parent['checks'][k],fine_pass_ordinals=[j for j in indices if fr[j]['checks'][k] is True],fine_fail_ordinals=[j for j in indices if fr[j]['checks'][k] is False],fine_undefined_ordinals=[j for j in indices if fr[j]['checks'][k] is None]) for k in CLAUSES}
            check(all(sum(len(v[k]) for k in ('fine_pass_ordinals','fine_fail_ordinals','fine_undefined_ordinals'))==len(indices) for v in transitions.values()))
        parents.append(dict(coarse_ordinal=i,fine_ordinals=indices,coarse_status=ps,fine_status=contract(children,match),masked_child_fail_ordinals=[j for j in indices if ps=='pass' and fr[j]['status']=='fail'],masked_child_withheld_ordinals=[j for j in indices if ps=='pass' and fr[j]['status']=='withheld'],pooled_fail_all_children_pass=ps=='fail' and all(v['status']=='pass' for v in children),clause_transitions=transitions))
    return dict(schema='pocket.lattice.l09.partition_refinement_quality.v1',input_sha256=sha(canon(q)),coarse_stdout_sha256=q['coarse_stdout_sha256'],fine_stdout_sha256=q['fine_stdout_sha256'],same_declared_evidence_verified=True,gap_free_refinement_verified=True,coverage_partition_conserved=True,units_match=match,coarse_contract_status=cs,fine_contract_status=fs,coarse_bands=cr,fine_bands=fr,global_=glob,parents=parents,scope='Exact caller-declared mathematical coverage on a strict partition refinement. No observed quality, measurement, policy recommendation, extrapolation or allocation.',actual_quality_verified=False,actual_observation_verified=False,actual_capacity_measured=False,resource_allocation_performed=False,policy_selected=False)
def main():
    try:
        check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_IN+1);check(len(raw)<=MAX_IN)
        q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no);check(len(canon(q))<=MAX_IN)
        result=audit(q);result['global']=result.pop('global_');out=canon(result)+b'\n';check(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,UnicodeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_REFINEMENT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
