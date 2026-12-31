"""Fixed L10→L12→L11 conditional synthetic composition; preview only."""
import hashlib
import json
import sys
import types
from fractions import Fraction
from itertools import product
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
PINS=(
('portable_lattice/l10/joint-feasibility/joint_feasibility.py',10217,'e3f2376b9b06db85822ae390b4175057bd04f25b3f7bf05b3ee93bdb2a9d9f05'),
('portable_lattice/l10/coupled-wave-bounds/coupled_bounds.py',8236,'eb9037cbdd40d1346bb7a0df74d79064eeb4a12416a33021b2ccc5f13413667b'),
('portable_lattice/l10/bounds/eligibility_bounds.py',5831,'cb301dbca836d3400b0cd1126a0c5ea8de277a681de68089f2832dd82950e4f8'),
('portable_lattice/l10/survey_flow.py',6051,'de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d'),
('portable_lattice/l12/roster-retention-bounds/retention_bounds.py',6774,'9301093878f1ea62cc729e48123c8d1823df8a9d6bccc7643c7f9795f9333e48'),
('portable_lattice/l12/attrition.py',4857,'036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'),
('portable_lattice/l11/dependency-locked-split/dependency_locked.py',9128,'8c9da8b639fce310faf91f329618743efe884819455827c67b1ba34d9479f0b9'),
('portable_lattice/l11/group_split.py',5953,'3896aa041aad416c8389b14b11b05bc784e1af60572fe972a670021195221e59'))
ERROR=b'{"error":{"code":"INVALID_INPUT","message":"Expected bounded literal compatible joined slice E inputs."}}\n'
MAX_WIRE=1048576
MAX_OUTPUT=4194304
MAX_ROSTER=12
MAX_U=8
METRIC='eligible_nonexcluded_recorded_response'
def check(x):
    if not x:raise ValueError('slice E incompatible')
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False).encode('ascii')
def h(v):return hashlib.sha256(canon(v)).hexdigest()
def exact(v,keys):check(type(v) is dict and set(v)==set(keys))
def _load():
    # All eight literal exact source pins preflight before any activation.
    # Only the three reviewed root modules compiled from held bytes here;
    # each original root independently verifies and activates same-byte
    # literal nested dependencies through its original pinned loader.
    saved=[]
    for path,size,pin in PINS:
        p=ROOT/path
        with p.open('rb') as f:raw=f.read(size+1)
        check(len(raw)==size and hashlib.sha256(raw).hexdigest()==pin)
        saved.append((p,raw))
    compiled=[(name,p,compile(b,str(p),'exec',dont_inherit=True)) for name,(p,b) in zip(('_slice_e_l10','_slice_e_l12','_slice_e_l11'),(saved[0],saved[4],saved[6]))]
    mods=[]
    for name,p,code in compiled:
        check(name not in sys.modules)
        m=types.ModuleType(name);m.__file__=str(p);sys.modules[name]=m;exec(code,m.__dict__);mods.append(m)
    return mods
try:l10,l12,l11=_load()
except (ValueError,OSError,ImportError,SyntaxError):sys.stderr.buffer.write(ERROR);raise SystemExit(2)

def _observed(r):
    # Explicit fixed common numerator semantics, only for eligible rows.
    return r['invited'] and r['response_status'] in ('complete','partial')
def _f(v):return None if v is None else dict(numerator=v.numerator,denominator=v.denominator)
def _cmp(a,op,b):return {'<':a<b,'<=':a<=b,'==':a==b,'>=':a>=b,'>':a>b}[op]
def _threshold_oracle(req,result):
    spec=req['coupled_request'];tables=[{r['id']:r for r in w['records']} for w in spec['waves']]
    unknown=[{i for i,r in tab.items() if r['eligibility']=='unknown'} for tab in tables]
    shared=set(spec['shared_unknown_ids']);variables=[(i,None) for i in sorted(shared)]+[(i,w) for w in range(2) for i in sorted(unknown[w]-shared)]
    check(len(variables)<=MAX_U)
    per=[0]*len(req['constraints']);found=defined=undef=bu=au=both=0;witness_ok=False
    for bits in product((False,True),repeat=len(variables)):
        assign=[{},{}]
        for (i,w),v in zip(variables,bits):
            for j in range(2):
                if w is None or w==j:assign[j][i]=v
        counts=[]
        for j,tab in enumerate(tables):
            eligible=[r for i,r in tab.items() if r['eligibility']=='eligible' or (r['eligibility']=='unknown' and assign[j][i])]
            counts.append((sum(_observed(r) for r in eligible),len(eligible)))
        (n,d),(m,e)=counts;bu+=not d;au+=not e;both+=not d and not e
        if not d or not e:undef+=1;continue
        defined+=1;before,after=Fraction(n,d),Fraction(m,e)
        vals={'before_rate':before,'after_rate':after,'change':after-before}
        matches=[_cmp(vals[x['target']],x['op'],Fraction(x['value'])) for x in req['constraints']]
        for k,yes in enumerate(matches):per[k]+=yes
        if not all(matches):continue
        found+=1
        w=result['satisfying_witness']
        if w is not None and w['unknown_assignments']==assign:
            witness_ok=(w['before']==dict(numerator=n,denominator=d) and w['after']==dict(numerator=m,denominator=e) and w['before_rate']==_f(before) and w['after_rate']==_f(after) and w['change']==_f(after-before))
    classification='feasible' if found else 'infeasible' if defined else 'undefined_only'
    check((result['assignment_count'],result['both_defined_assignment_count'],result['undefined_assignment_count'],result['before_undefined_assignment_count'],result['after_undefined_assignment_count'],result['both_undefined_assignment_count'],result['satisfying_assignment_count'],result['defined_nonsatisfying_assignment_count'],result['classification'])==(2**len(variables),defined,undef,bu,au,both,found,defined-found,classification))
    check(per==[x['satisfying_assignment_count'] for x in result['constraint_results']])
    check(witness_ok if found else result['satisfying_witness'] is None)
    return tables

def _retention_oracle(result,expected_states,ids):
    check(result['known_states']==expected_states and result['baseline_roster']==sorted(ids))
    cells=[(i,j) for i in ids for j,s in enumerate(expected_states[i]) if s=='U']
    check(len(cells)<=MAX_U)
    stats=[{mode:[[],[],False] for mode in ('repeat','by_horizon','continuous')} for _ in range(2)]
    for choices in product('OMI',repeat=len(cells)):
        states={i:list(expected_states[i]) for i in ids}
        for (i,j),v in zip(cells,choices):states[i][j]=v
        for end in range(2):
            for mode in stats[end]:
                count=denom=0
                for i in ids:
                    v=states[i][:end+1]
                    if mode=='repeat':o,e=v[-1]=='O',v[-1]!='I'
                    elif mode=='by_horizon':o,e='O' in v,any(x!='I' for x in v)
                    else:o,e=all(x=='O' for x in v),all(x!='I' for x in v)
                    count+=o;denom+=e
                s=stats[end][mode];s[0].append(count)
                if denom:s[1].append(Fraction(count,denom))
                else:s[2]=True
    summaries=[]
    for j,horizon in enumerate(result['horizons']):
        summary={}
        for mode,s in stats[j].items():
            m=horizon['metrics'][mode];counts=[min(s[0]),max(s[0])]
            frac=[str(Fraction(x,len(ids))) for x in counts] if ids else None
            ratio=[str(min(s[1])),str(max(s[1]))] if s[1] else None
            check(m['roster_count_bounds']==counts and m['roster_fraction_bounds']==frac and m['eligible_ratio_bounds']==ratio and m['undefined_eligible_ratio_possible']==s[2])
            summary[mode]=dict(roster_count_bounds=counts,roster_fraction_bounds=frac,eligible_ratio_bounds=ratio,undefined_eligible_ratio_possible=s[2])
        summaries.append(dict(wave=horizon['wave'],metrics=summary))
    return summaries

def _partition_oracle(req,result):
    rows={r['record_id']:r['group_id'] for r in req['records']};groups=set(rows.values())
    weights={p['partition']:p['weight'] for p in req['partitions']};total=sum(weights.values())
    for key in ('before','after'):
        adj={g:set() for g in groups}
        for e in req['edges_'+key]:
            adj[e['left']].add(e['right']);adj[e['right']].add(e['left'])
        needed=set(groups);expected={};labels={}
        while needed:
            first=min(needed);seen={first};pending=[first]
            while pending:
                cur=pending.pop()
                for nxt in adj[cur]-seen:seen.add(nxt);pending.append(nxt)
            needed-=seen;members=sorted(seen)
            cid=members[0] if len(members)==1 else 'component-sha256:'+hashlib.sha256(b'pocket-lattice-l11-lock-component-v1\0'+json.dumps(members,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
            payload=json.dumps([req['salt'],cid],sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
            digest=hashlib.sha256(b'pocket-lattice-l11-group-v1\0'+payload).hexdigest()
            bucket=int(digest,16)*total//(1<<256);offset=0
            for label,weight in sorted(weights.items()):
                offset+=weight
                if bucket<offset:break
            expected[cid]=(members,label)
            for g in members:labels[g]=label
        actual=result[key]
        check({c['component_id']:(c['members'],c['partition']) for c in actual['components']}==expected and actual['component_count']==len(expected))
        assignments=actual['record_assignments']
        check(len(assignments)==len(rows) and {r['record_id']:(r['group_id'],r['partition']) for r in assignments}=={i:(g,labels[g]) for i,g in rows.items()})

def audit(req):
    exact(req,('threshold','retention','partition','upstream_receipts'))
    t,r,p,expected=(req[k] for k in ('threshold','retention','partition','upstream_receipts'))
    exact(t,('coupled_request','metric','constraints'))
    exact(t['coupled_request'],('roster_ids','waves','shared_unknown_ids'))
    exact(r,('baseline_roster','later_waves','selected_waves','records'))
    exact(expected,('threshold_sha256','retention_sha256'))
    check(t['metric']==METRIC)
    ids=t['coupled_request']['roster_ids'];waves=t['coupled_request']['waves']
    check(type(ids) is list and len(ids)<=MAX_ROSTER and type(waves) is list and len(waves)==2)
    check(type(r['baseline_roster']) is list and len(r['baseline_roster'])<=MAX_ROSTER and type(r['later_waves']) is list and len(r['later_waves'])==2)
    # Actual pinned producers execute their own validation, never use
    # caller's receipt as evidence. Explicit exact receipt digests compare.
    tr=l10.audit(t);rr=l12.audit(r)
    check(expected==dict(threshold_sha256=h(tr),retention_sha256=h(rr)))
    wids=[w['wave_id'] for w in waves]
    check(set(ids)==set(r['baseline_roster']) and r['later_waves']==wids and r['selected_waves']==wids)
    check(type(p) is dict and set(p) in ({'records','salt','partitions','edges_before','edges_after'},{'records','salt','partitions','edges_before','edges_after','legacy_assignments'}))
    check(type(p['records']) is list and len(p['records'])==len(ids))
    for row in p['records']:exact(row,('record_id','group_id'))
    check(set(row['record_id'] for row in p['records'])==set(ids))
    tables=_threshold_oracle(t,tr)
    records=[];states={i:'' for i in ids};known_counts=[]
    for wave,tab in zip(wids,tables):
        counts=dict(wave=wave,known_eligible_observed=0,known_eligible_missing=0,known_ineligible=0,explicit_survey_unknown=0,survey_unreported=0)
        for i in ids:
            row=tab.get(i)
            if row is None:state='U';counts['survey_unreported']+=1
            elif row['eligibility']=='unknown':state='U';counts['explicit_survey_unknown']+=1
            elif row['eligibility']=='eligible':
                state='O' if _observed(row) else 'M';counts['known_eligible_observed' if state=='O' else 'known_eligible_missing']+=1
                records.append(dict(id=i,wave=wave,eligible=True,observed=state=='O'))
            else:
                state='I';counts['known_ineligible']+=1;records.append(dict(id=i,wave=wave,eligible=False,observed=False))
            states[i]+=state
        known_counts.append(counts)
    # L12 absence is unreported in that explicit roster—not evidence of
    # survey absence. Exact projected known row set, no assigned U values.
    check(sorted(map(canon,records))==sorted(map(canon,r['records'])))
    summaries=_retention_oracle(rr,states,ids)
    keys=('classification','assignment_count','both_defined_assignment_count','undefined_assignment_count','satisfying_assignment_count','defined_nonsatisfying_assignment_count','before_undefined_assignment_count','after_undefined_assignment_count','both_undefined_assignment_count')
    threshold={k:tr[k] for k in keys}
    status='threshold_'+tr['classification'];preview=None;called=['L10','L12'];witness_rates=None
    if tr['classification']=='feasible':
        # Existence compatibility: all L10-reported hypothetical memberships
        # are allowed by L12 U where not known; nonreported roster U may be
        # ineligible in a witness model, without asserting that they are.
        witness=tr['satisfying_witness'];rates=[witness['before_rate'],witness['after_rate']]
        for j,rate in enumerate(rates):
            # Construct *only* an internal counterfactual compatibility
            # witness: each L10-reported unknown uses its explicit bit;
            # survey-unreported cells remain unconstrained, modeled I
            # solely to demonstrate existence under the L12 U domain.
            compatible=[]
            for i in ids:
                row=tables[j].get(i);original=states[i][j]
                if row is None:cell='I'
                elif row['eligibility']=='unknown':
                    cell=('O' if _observed(row) else 'M') if witness['unknown_assignments'][j][i] else 'I'
                else:cell='I' if row['eligibility']=='ineligible' else ('O' if _observed(row) else 'M')
                check(original=='U' or cell==original);compatible.append(cell)
            n,d=compatible.count('O'),sum(c!='I' for c in compatible)
            check(d>0 and _f(Fraction(n,d))==rate)
            check(witness[['before','after'][j]]==dict(numerator=n,denominator=d))
            bounds=summaries[j]['metrics']['repeat']['eligible_ratio_bounds']
            check(bounds is not None and Fraction(bounds[0])<=Fraction(rate['numerator'],rate['denominator'])<=Fraction(bounds[1]))
        witness_rates=dict(before=rates[0],after=rates[1],compatibility='hypothetical eligible-denominator repeat only; never roster denominator or actual status')
        # Only this gate can invoke the third actual family.
        preview=l11.audit(p);_partition_oracle(p,preview);called.append('L11');status='conditional_preview_available'
    result=dict(schema='pocket.lattice.l20.slice_e.v1',scope='Fixed literal synthetic compatibility and conditional prospective preview; no inferred identities, eligibility, actual assignment, statistical independence or training.',status=status,
        input_sha256=h(req),adapter_sha256=h(dict(known_records=records,known_states=states,known_unknown_counts=known_counts)),
        receipts=dict(threshold_sha256=h(tr),retention_sha256=h(rr),partition_sha256=None if preview is None else h(preview)),
        input_digests=dict(threshold_sha256=h(t),retention_sha256=h(r),partition_sha256=h(p)),
        known_unknown_counts=known_counts,threshold=threshold,retention_horizons=summaries,hypothetical_eligible_rate_compatibility=witness_rates,
        partition_preview=preview,actual_partition_change_performed=False,training_performed=False,eligibility_inferred=False,
        coverage=dict(executed_families=called,executed_count=len(called),portfolio_total=19,unexecuted_families=[f'L{i:02}' for i in range(1,20) if f'L{i:02}' not in called],external_completeness_verified=False))
    check(len(canon(result))<=MAX_OUTPUT)
    return result

def pairs(xs):
    d={}
    for k,v in xs:check(k not in d);d[k]=v
    return d
def integer(v):check(len(v)<=8);return int(v)
def badnum(_):raise ValueError('invalid number')
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_WIRE+1);check(len(raw)<=MAX_WIRE)
        r=audit(json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=badnum,parse_constant=badnum))
    except (ValueError,TypeError,KeyError,IndexError,UnicodeError,OverflowError,RecursionError,ZeroDivisionError,RuntimeError):
        sys.stderr.buffer.write(ERROR);return 2
    sys.stdout.buffer.write(canon(r)+b'\n');return 0
if __name__=='__main__':raise SystemExit(main())
