"""Explicit synthetic partial survey-cohort/panel-horizon denominator bridge."""
import collections,hashlib,json,math,os,re,subprocess,sys,tempfile
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=[["portable_lattice/l10/disposition-partition-rollup/partition_rollup.py",10822,"1dda8b6615f59689d31266c5de561c9f3810f44f4c9556ab14ae5318dd11838e"],["portable_lattice/l10/disposition-report-reconciliation/disposition_report.py",13618,"2f144b2a380e21aa77afd236871381bd5522f8f58d70371caaef6710902ca71c"],["portable_lattice/l10/response-field-availability/response_availability.py",9585,"f8c92e3417e65e383b4dc79022b8f56915b5b581f6d1dd870284a2a8c9231ffd"],["portable_lattice/l10/survey_flow.py",6051,"de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d"],["portable_lattice/l06/missingness.py",6459,"ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7"],["portable_lattice/l12/shared-horizon-reporting-contract/horizon_contract.py",10128,"e9de30d09ab83d1b4f9c41f0349d834017b71ab0a310050dd8d162eded1f86e2"],["portable_lattice/l12/stratified-panel-coverage-contract/coverage_contract.py",10322,"9a44871ad3fb187998b22fd2058db1fe1be9f3105a44c03f711f74d1daefa34c"],["portable_lattice/l12/balanced/balanced_panel.py",10419,"c88a71e57ecc8321f39381252f5ae81e34e49307958199a4abebdf4562cee2b1"],["portable_lattice/l12/attrition.py",4857,"036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427"]]
SP=PINS[0][0];PP=PINS[5][0]
SLIMIT=5*(3*1048576+4096)+32768;PLIMIT=2*1048576+4096;LIMIT=SLIMIT+PLIMIT+32768
DS=('not_invited','invited_none','partial','complete','excluded')
AS=('all_observed','absent_only','null_only','absent_and_null')
ES=('eligible','ineligible','unknown');HS=('all_observed','complete_known_not_all_observed','unknown_in_history')
SC=('included','outside_eligibility','outside_invitation_domain')
class PinError(ValueError):pass
def need(x):
    if not x:raise ValueError('INVALID_DENOMINATOR_BRIDGE')
def exact(x,ks):need(type(x) is dict and set(x)==set(ks))
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(x):need(type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None)
def pairs(xs):
    d={}
    for k,v in xs:need(k not in d);d[k]=v
    return d
def integer(s):need(len(s)<=17);v=int(s);need(abs(v)<2**53);return v
def real(s):need(len(s)<=620);v=float(s);need(math.isfinite(v));return v
def bad(_):raise ValueError('INVALID_NUMBER')
def parse(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=real,parse_constant=bad)
def pins():
    held=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        try:
            if p.is_symlink() or p.parent.is_symlink():raise PinError()
            with p.open('rb') as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        held.append((rel,b))
    return held
def actual(root,entry,side):
    exact(side,('request','stdout_sha256'));pin(side['stdout_sha256']);b=canon(side['request'])
    need(entry in (SP,PP));is_s=entry==SP;need(len(b)<=(SLIMIT if is_s else PLIMIT))
    r=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=b,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},capture_output=True,timeout=650 if is_s else 520)
    need(r.returncode==0 and not r.stderr and len(r.stdout)<=1048576 and sha(r.stdout)==side['stdout_sha256'])
    v=parse(r.stdout);need(canon(v)+b'\n'==r.stdout)
    if is_s:
        need(v['schema']=='pocket.lattice.l10.disposition_partition_rollup.v1' and v['input_sha256']==sha(b) and v['exact_disjoint_dual_ordinal_coverage'] is True and v['exact_typed_commuting_projection'] is True)
        need(v['parent_stdout_sha256']==side['request']['parent']['stdout_sha256'] and v['cohort_stdout_sha256']==[x['stdout_sha256'] for x in side['request']['cohorts']])
        need(all(v[k] is False for k in ('raw_rows_disclosed','raw_ordinals_disclosed','identity_inferred','actual_eligibility_inferred','population_inference_verified','selection_performed','report_modified')))
    else:
        need(v['schema']=='pocket.lattice.l12.shared_horizon_reporting_contract.v1' and v['request_sha256']==sha(b))
        need(v['left_stdout_sha256']==side['request']['left']['stdout_sha256'] and v['right_stdout_sha256']==side['request']['right']['stdout_sha256'])
        need(all(v[k] is False for k in ('identity_inferred','eligibility_inferred','dropout_inferred','raw_labels_emitted','selection_performed','authorization_granted')))
    return v
def s_matrix(c):return {d:{a:sum(n for (e,s,t,u),n in c.items() if (t,u)==(d,a)) for a in AS} for d in DS}
def restrict(c,p):return collections.Counter({k:n for k,n in c.items() if p(k)})
def total(c):return sum(c.values())
def fraction(n,d):return dict(numerator=n,denominator=d,ratio=str(Fraction(n,d)) if d else None)
def s_ledger(c):
    inc=restrict(c,lambda k:k[1]==SC[0]);oe=restrict(c,lambda k:k[1]==SC[1]);od=restrict(c,lambda k:k[1]==SC[2])
    es={}
    for e in ES:
        ce=restrict(c,lambda k:k[0]==e);ie=restrict(inc,lambda k:k[0]==e)
        es[e]=dict(all_supplied_count=total(ce),included_count=total(ie),outside_count=total(ce)-total(ie),all_supplied_disposition_matrix=s_matrix(ce),included_disposition_matrix=s_matrix(ie))
    return dict(total_supplied_records=total(c),actual_domain_count=total(inc),actual_disposition_matrix=s_matrix(inc),outside_eligibility=dict(count=total(oe),matrix=s_matrix(oe)),outside_invitation_domain=dict(count=total(od),matrix=s_matrix(od)),static_eligibility_ledgers=es)
def s_mets(c):
    inc=restrict(c,lambda k:k[1]==SC[0]);n=total(inc)
    co=restrict(inc,lambda k:k[2]=='complete');nr=restrict(inc,lambda k:k[2] in ('complete','partial'));iv=restrict(inc,lambda k:k[2]!='not_invited');ex=restrict(iv,lambda k:k[2]=='excluded')
    return dict(invited_over_domain=fraction(total(iv),n),complete_over_domain=fraction(total(co),n),nonexcluded_recorded_over_invited=fraction(total(nr),total(iv)),complete_all_observed_over_complete=fraction(total(restrict(co,lambda k:k[3]==AS[0])),total(co)),nonexcluded_recorded_all_observed_over_nonexcluded_recorded=fraction(total(restrict(nr,lambda k:k[3]==AS[0])),total(nr)),excluded_over_invited=fraction(total(ex),total(iv)))
def survey(q,r):
    pq=q['parent']['request'];a=pq['availability_request'];report=pq['report']
    records=a['survey']['request']['records'];rows=a['analysis']['request']['rows'];cols=a['analysis']['request']['columns'];pairs={x['survey']:x['analysis'] for x in a['ordinal_pairs']}
    need(len(records)==len(rows)==len(pairs)<=256 and set(pairs)==set(pairs.values())==set(range(len(records))))
    owners={}
    for c,x in enumerate(q['cohorts']):
        for i in x['survey_ordinals']:
            need(type(i) is int and 0<=i<len(records) and i not in owners);owners[i]=c
    need(len(owners)==len(records) and len(q['cohorts'])==r['cohort_count']==len(r['cohort_actual_ledgers'])==len(r['cohort_report_matches']))
    states={}
    for i,x in enumerate(records):
        row=rows[pairs[i]];e=x['eligibility'];d=DS[0] if not x['invited'] else DS[1] if x['response_status']=='none' else x['response_status']
        absent=any(k not in row for k in cols);null=any(k in row and row[k] is None for k in cols)
        av=AS[3 if absent and null else 1 if absent else 2 if null else 0]
        scope=SC[1] if e not in report['eligibilities'] else SC[2] if report['domain']=='invited_only' and not x['invited'] else SC[0]
        states[i]=(owners[i],e,scope,d,av)
    co=[collections.Counter(v[1:] for v in states.values() if v[0]==i) for i in range(len(q['cohorts']))]
    whole=collections.Counter(v[1:] for v in states.values())
    need(s_ledger(whole)==r['actual_rollup'])
    for c,l in zip(co,r['cohort_actual_ledgers']):need(s_ledger(c)==l)
    for m in r['metric_rollup']:
        k=m['metric'];need(s_mets(whole)[k]==m['actual_pooled'] and [s_mets(c)[k] for c in co]==m['cohort_actual'])
    return states,co
def p_mat(c):return {a:{b:c[a,b] for b in HS} for a in HS}
def rat(n,d):
    if not d:return None
    x=Fraction(n,d);return dict(numerator=x.numerator,denominator=x.denominator)
def p_summary(c):
    n=total(c);lk=sum(v for (a,b),v in c.items() if a!=HS[2]);rk=sum(v for (a,b),v in c.items() if b!=HS[2]);lo=sum(v for (a,b),v in c.items() if a==HS[0]);ro=sum(v for (a,b),v in c.items() if b==HS[0]);j=sum(v for (a,b),v in c.items() if HS[2] not in (a,b));o=c[HS[0],HS[0]]
    return dict(roster_count=n,history_matrix=p_mat(c),left_known_count=lk,right_known_count=rk,left_all_observed_count=lo,right_all_observed_count=ro,joint_known_count=j,joint_all_observed_count=o,joint_known_fraction=rat(j,n),joint_all_observed_of_joint_known=rat(o,j))
def panel(q,r):
    a=q['left']['request'];b=q['right']['request'];roster=a['roster'];need(len(roster)<=256 and len(set(roster))==len(roster))
    need(all(canon(a[k])==canon(b[k]) for k in ('roster','records','strata','waves')) and len(a['strata'])==len(r['strata']))
    rd={(x['id'],x['wave']):'O' if x['observed'] else 'M' if x['eligible'] else 'I' for x in a['records']};need(len(rd)==len(a['records']))
    L=a['selected_waves'];R=b['selected_waves'];common=[w for w in L if w in R];exl=[w for w in L if w not in R];exr=[w for w in R if w not in L]
    def history(i,ws):
        z=[rd.get((roster[i],w),'U') for w in ws];need(z)
        return HS[2] if 'U' in z else HS[0] if all(x=='O' for x in z) else HS[1]
    states={};margins=[]
    for k,(d,t) in enumerate(zip(a['strata'],r['strata']),1):
        ords=d['roster_ordinals'];c=collections.Counter()
        for i in ords:
            need(type(i) is int and 0<=i<len(roster) and i not in states)
            x,y=history(i,L),history(i,R);states[i]=(k,x,y);c[x,y]+=1
        summary=p_summary(c);need(t['stratum_ordinal']==k and all(t[x]==v for x,v in summary.items()))
        def scope(ws):
            if not ws:return None
            z=[history(i,ws) for i in ords];n=len(z);known=sum(x!=HS[2] for x in z);o=sum(x==HS[0] for x in z)
            return dict(wave_count=len(ws),known_count=known,observed_count=o,known_fraction=rat(known,n),observed_fraction=rat(o,n))
        need(t['overlap']==scope(common) and t['left_exclusive']==scope(exl) and t['right_exclusive']==scope(exr))
        margins.append(c)
    need(len(states)==len(roster))
    return states,margins
def project(c,indices):
    out=collections.Counter()
    for k,n in c.items():out[tuple(k[i] for i in indices)]+=n
    return out
def sparse(c,keys):return [dict(zip(keys,k),count=v) for k,v in sorted(c.items()) if v]
def audit(q):
    exact(q,('survey','panel','links'))
    # Fixed independent producers both validated before output; no caller-selected source.
    held=pins()
    with tempfile.TemporaryDirectory(prefix='l10-q-reviewed-') as td:
        root=Path(td)
        for rel,b in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        sr=actual(root,SP,q['survey']);pr=actual(root,PP,q['panel'])
        for rel,b in held:need((root/rel).read_bytes()==b)
    ss,sm=survey(q['survey']['request'],sr);ps,pm=panel(q['panel']['request'],pr)
    links=q['links'];need(type(links) is list and len(links)<=min(len(ss),len(ps),256));seen_s=set();seen_p=set();joined=collections.Counter()
    for l in links:
        exact(l,('survey_ordinal','roster_ordinal'));i=l['survey_ordinal'];j=l['roster_ordinal']
        need(type(i) is int and type(j) is int and i in ss and j in ps and i not in seen_s and j not in seen_p)
        seen_s.add(i);seen_p.add(j);joined[ss[i]+ps[j]]+=1
    us=collections.Counter(v for i,v in ss.items() if i not in seen_s);up=collections.Counter(v for j,v in ps.items() if j not in seen_p)
    # Independent sparse projections conserve complete anonymous margins.
    need(project(joined,range(5))+us==collections.Counter(ss.values()) and project(joined,range(5,8))+up==collections.Counter(ps.values()))
    need(total(joined)==len(links) and len(links)+total(us)==len(ss) and len(links)+total(up)==len(ps))
    sk=('cohort_ordinal','eligibility','scope','disposition','availability');pk=('stratum_ordinal','left_history','right_history')
    def num(f):return sum(n for k,n in joined.items() if f(k))
    def inc(k):return k[2]==SC[0]
    def complete(k):return inc(k) and k[3]=='complete'
    def known(k):return HS[2] not in k[6:8]
    def observed(k):return k[6]==k[7]==HS[0]
    summary=dict(linked_count=total(joined),included_survey=num(inc),jointly_known=num(known),joint_all_observed=num(observed),included_and_jointly_known=num(lambda k:inc(k) and known(k)),included_and_joint_all_observed=num(lambda k:inc(k) and observed(k)),included_complete=num(complete),included_complete_and_jointly_known=num(lambda k:complete(k) and known(k)),included_complete_and_joint_all_observed=num(lambda k:complete(k) and observed(k)))
    return dict(schema='pocket.lattice.l10.partition_horizon_denominator_bridge.v1',input_sha256=sha(canon(q)),survey_stdout_sha256=q['survey']['stdout_sha256'],panel_stdout_sha256=q['panel']['stdout_sha256'],survey_margins=[dict(cohort_ordinal=i,**s_ledger(x)) for i,x in enumerate(sm)],panel_margins=[dict(stratum_ordinal=i,**p_summary(x)) for i,x in enumerate(pm,1)],linked_cube=sparse(joined,sk+pk),unmatched_survey_cube=sparse(us,sk),unmatched_panel_cube=sparse(up,pk),linked_summary=summary,unmatched_survey_count=total(us),unmatched_panel_count=total(up),survey_report_match={k:sr[k] for k in ('parent_report_matches','all_cohort_reports_match','cohort_report_matches','claim_rollup_matches_parent')},panel_contract_disposition=pr['overall_disposition'],complete_margins_reconciled=True,raw_rows_disclosed=False,raw_link_ordinals_disclosed=False,identity_inferred=False,actual_eligibility_inferred=False,dropout_inferred=False,population_inference_verified=False,selection_performed=False)
def main():
    try:
        need(len(sys.argv)==1);b=sys.stdin.buffer.read(LIMIT+1);need(len(b)<=LIMIT);q=parse(b);need(len(canon(q))<=LIMIT)
        out=canon(audit(q))+b'\n';need(len(out)<=1048576);sys.stdout.buffer.write(out);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_DENOMINATOR_BRIDGE"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
