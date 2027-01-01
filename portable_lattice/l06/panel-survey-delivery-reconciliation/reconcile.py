"""Fixed synthetic panel delivery and survey disposition evidence reconciliation."""
import hashlib,json,math,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l06/quality-contract-regression/regression.py', 10899, '99ddd7b20335371f1fac6cf922f4456efee7fd7f6b3643e137c9073e98d5e2c7'), ('portable_lattice/l06/ordinal-stratum-quality-contract/quality_contract.py', 8651, '1057879e808120c12310721669582f02d8ec2c05c26c68bf909e534a142c1c37'), ('portable_lattice/l06/missingness.py', 6459, 'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'), ('portable_lattice/l01/schema_drift.py', 6188, 'ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9'), ('portable_lattice/l12/panel-reporting-regression/panel_regression.py', 10956, '6f629d02ac04932add7e34dae451b695c5bedbf7ec73626dbbfe6e2921fdc67f'), ('portable_lattice/l12/stratified-panel-coverage-contract/coverage_contract.py', 10322, '9a44871ad3fb187998b22fd2058db1fe1be9f3105a44c03f711f74d1daefa34c'), ('portable_lattice/l12/balanced/balanced_panel.py', 10419, 'c88a71e57ecc8321f39381252f5ae81e34e49307958199a4abebdf4562cee2b1'), ('portable_lattice/l12/attrition.py', 4857, '036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'), ('portable_lattice/l06/panel-observed-delivery-quality/delivery_quality.py', 12754, '47a08423664541d2ddb780bd2274a5bdea9e1de2a13b082a68a47f4c8c63b4bf'), ('portable_lattice/l10/response-field-availability/response_availability.py', 9585, 'f8c92e3417e65e383b4dc79022b8f56915b5b581f6d1dd870284a2a8c9231ffd'), ('portable_lattice/l10/survey_flow.py', 6051, 'de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d'), ('portable_lattice/l10/disposition-report-reconciliation/disposition_report.py', 13618, '2f144b2a380e21aa77afd236871381bd5522f8f58d70371caaef6710902ca71c'))
T='portable_lattice/l06/panel-observed-delivery-quality/delivery_quality.py'
O='portable_lattice/l10/disposition-report-reconciliation/disposition_report.py'
TCAP=2*(2*1048576+4096)+16384
OCAP=3*1048576+4096
LIMIT=TCAP+2*OCAP+32768
DS=('not_invited','invited_none','partial','complete','excluded')
AV=('all_observed','absent_only','null_only','absent_and_null')
EL=('eligible','ineligible','unknown')
SC=('included','outside_eligibility','outside_invitation_domain')
TYPES={bool:'boolean',int:'integer',float:'real',str:'string'}
class PinError(ValueError):pass
def need(x):
    if not x:raise ValueError('INVALID_PANEL_SURVEY_RECONCILIATION')
def keys(x,k):need(type(x)is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def pairs(p):
    d={}
    for k,v in p:need(k not in d);d[k]=v
    return d
def integer(s):
    need(s!='-0' and len(s)<=17);v=int(s);need(abs(v)<=2**53-1);return v
def real(s):need(len(s)<=512);v=float(s);need(math.isfinite(v));return v
def bad(_):raise ValueError('INVALID_NUMBER')
def parse(raw):return json.loads(raw.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=real,parse_constant=bad)
def sources():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        if any(x.is_symlink() for x in (p,*p.parents) if ROOT in (x,*x.parents)):raise PinError()
        try:
            with p.open('rb') as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        out.append((rel,b))
    return out
def actual(root,z,entry):
    keys(z,('request','stdout_sha256'));need(type(z['stdout_sha256'])is str and re.fullmatch('[0-9a-f]{64}',z['stdout_sha256']))
    raw=canon(z['request']);need(len(raw)<=(TCAP if entry==T else OCAP))
    p=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=raw,cwd=root,env={'LC_ALL':'C','TZ':'UTC'},capture_output=True,timeout=900 if entry==T else 240)
    need(p.returncode==0 and not p.stderr and len(p.stdout)<=262144 and sha(p.stdout)==z['stdout_sha256'])
    r=parse(p.stdout);need(canon(r)+b'\n'==p.stdout)
    if entry==T:
        need(r['schema']=='pocket.lattice.l06.panel_observed_delivery_quality.v1' and r['request_sha256']==sha(raw))
        need(r['selected_wave_ordinal']==z['request']['selected_wave_ordinal'] and r['quality_stdout_sha256']==z['request']['quality']['stdout_sha256'] and r['panel_stdout_sha256']==z['request']['panel']['stdout_sha256'])
        need(all(r[k] is False for k in ('inferred_record_identity','inferred_unreceived_quality','population_inference_performed','raw_names_or_values_emitted','authorization_granted','selection_performed')))
    else:
        m=z['request']['availability_request'];need(r['schema']=='pocket.lattice.l10.disposition_report_reconciliation.v1' and r['input_sha256']==sha(raw))
        need((r['availability_stdout_sha256'],r['survey_stdout_sha256'],r['analysis_stdout_sha256'])==(z['request']['availability_stdout_sha256'],m['survey']['stdout_sha256'],m['analysis']['stdout_sha256']))
        need(all(r[k] is False for k in ('raw_ids_disclosed','raw_fields_disclosed','raw_reasons_disclosed','identity_inferred','actual_eligibility_inferred','population_inference_verified','report_modified')))
    return r
def ratio(n,d):return dict(numerator=n,denominator=d,ratio=str(Fraction(n,d)) if d else None)
def matrix(c):return {d:{a:sum(v for (_,_,dd,aa),v in c.items() if dd==d and aa==a) for a in AV} for d in DS}
def availability(row,cols):
    absent=any(c not in row for c in cols);null=any(c in row and row[c] is None for c in cols)
    return 'absent_and_null' if absent and null else 'absent_only' if absent else 'null_only' if null else 'all_observed'
def sparse(c):return [dict(scope=s,eligibility=e,disposition=d,availability=a,quality=q,count=n) for (s,e,d,a,q),n in sorted(c.items()) if n]
def metrics(c):
    d=sum(c.values());complete=sum(n for (s,e,k,a,q),n in c.items() if s=='included' and k=='complete')
    qual=sum(n for (s,e,k,a,q),n in c.items() if s=='included' and k=='complete' and q=='conforming')
    return dict(linked_rows=d,linked_included_complete=ratio(complete,d),linked_conforming_complete=ratio(qual,complete))
def side(tq,tr,oq,orr,label,links):
    sr=tq['quality']['request'];pr=tq['panel']['request'];flat=sr[label]['request'];panel=pr[label]['request'];rows=flat['rows'];cols=[x['name'] for x in flat['columns']]
    m=oq['availability_request'];analytic=m['analysis']['request']['rows'];records=m['survey']['request']['records'];spec=oq['report']
    need(len(rows)<=256 and len(analytic)==len(records)<=256 and cols==m['analysis']['request']['columns'])
    relation={x['analysis']:x['survey'] for x in m['ordinal_pairs']};need(len(relation)==len(m['ordinal_pairs'])==len(records) and set(relation)==set(relation.values())==set(range(len(records))))
    complete={};full=Counter()
    for j,row in enumerate(analytic):
        r=records[relation[j]];e=r['eligibility'];d='not_invited' if not r['invited'] else 'invited_none' if r['response_status']=='none' else r['response_status']
        s='outside_eligibility' if e not in spec['eligibilities'] else 'outside_invitation_domain' if spec['domain']=='invited_only' and not r['invited'] else 'included'
        a=availability(row,cols);need(e in EL and d in DS);complete[j]=(s,e,d,a);full[complete[j]]+=1
    need(orr['declared_eligibilities']==spec['eligibilities'] and orr['declared_domain']==spec['domain'] and orr['total_supplied_records']==len(analytic))
    for s in SC:
        c=Counter({k:n for k,n in full.items() if k[0]==s});r=orr if s=='included' else orr[s]
        need(matrix(c)==r['actual_disposition_matrix' if s=='included' else 'matrix'] and sum(c.values())==r['actual_domain_count' if s=='included' else 'count'])
    for e in EL:
        c=Counter({k:n for k,n in full.items() if k[1]==e});i=Counter({k:n for k,n in c.items() if k[0]=='included'});d=orr['static_eligibility_ledgers'][e]
        need(d==dict(all_supplied_count=sum(c.values()),included_count=sum(i.values()),outside_count=sum(c.values())-sum(i.values()),all_supplied_disposition_matrix=matrix(c),included_disposition_matrix=matrix(i)))
    need(type(links)is list and len(links)==len(rows));linked={};used=set()
    for x in links:
        keys(x,('flat_row_ordinal','analytic_ordinal'));i,j=x['flat_row_ordinal'],x['analytic_ordinal']
        need(type(i)is int and type(j)is int and 0<=i<len(rows) and j in complete and i not in linked and j not in used and canon(rows[i])==canon(analytic[j]))
        linked[i]=j;used.add(j)
    need(set(linked)==set(range(len(rows))))
    qmask={i:all(c['name'] in row and row[c['name']] is not None and TYPES.get(type(row[c['name']])) in c['allowed_observed_types'] for c in flat['columns']) for i,row in enumerate(rows)}
    wave=panel['selected_waves'][tq['selected_wave_ordinal']-1];rec={(x['id'],x['wave']):x for x in panel['records']}
    pmap=tq['pair_map'];need(len(pmap)==len(tr['pairs']));groups=[];union=Counter();seen=set();panel_seen=set()
    for index,mp in enumerate(pmap):
        qg=flat['strata'][sr['stratum_pairs'][mp['quality_pair_ordinal']-1][label+'_stratum_ordinal']-1]['row_ordinals']
        pg=panel['strata'][pr['stratum_pairs'][mp['panel_pair_ordinal']-1][label+'_stratum_ordinal']-1]['roster_ordinals']
        people=[rec.get((panel['roster'][j],wave)) for j in pg];known=sum(x is not None and x['eligible'] for x in people);obs=sum(x is not None and x['observed'] for x in people);unknown=sum(x is None for x in people);ineligible=sum(x is not None and not x['eligible'] for x in people)
        need(not seen.intersection(qg) and not panel_seen.intersection(pg));seen.update(qg);panel_seen.update(pg)
        c=Counter((*complete[linked[i]],'conforming' if qmask[i] else 'nonconforming') for i in qg);k=sum(qmask[i] for i in qg);d=len(qg);v=tr['pairs'][index][label]
        need(tr['pairs'][index]['pair_ordinal']==index+1 and (v['known_eligible'],v['observed'],v['delivered'],v['joint_conforming'],v['unreceived_observed'])==(known,obs,d,k,obs-d) and 0<=k<=d<=obs<=known and known+unknown+ineligible==len(pg))
        union.update(c);groups.append(dict(pair_ordinal=index+1,known_eligible=known,panel_observed=obs,panel_unknown=unknown,panel_ineligible=ineligible,panel_unreceived_observed=obs-d,delivered=d,joint_conforming=k,linked_cube=sparse(c),**metrics(c)))
    need(seen==set(range(len(rows))) and panel_seen==set(range(len(panel['roster']))))
    residual=Counter((*v,'survey_only') for j,v in complete.items() if j not in used);recombined=Counter()
    for k,n in (union+residual).items():recombined[k[:4]]+=n
    need(recombined==full and sum(union.values())==len(rows) and sum(residual.values())+len(rows)==len(records))
    return dict(groups=groups,linked_cube=sparse(union),survey_only_cube=sparse(residual),survey_only_rows=sum(residual.values()),survey_total=len(records),survey_included=orr['actual_domain_count'],survey_report_disposition=orr['disposition'],
      known_eligible=sum(g['known_eligible'] for g in groups),panel_observed=sum(g['panel_observed'] for g in groups),panel_unknown=sum(g['panel_unknown'] for g in groups),panel_ineligible=sum(g['panel_ineligible'] for g in groups),panel_unreceived_observed=sum(g['panel_unreceived_observed'] for g in groups),delivered=len(rows),joint_conforming=sum(qmask.values()),**metrics(union))
def audit(q):
    keys(q,('delivery','before_survey','after_survey','before_links','after_links'));need(len(canon(q))<=LIMIT)
    a,b=[q[k]['request']['report'] for k in ('before_survey','after_survey')];need(canon(a['eligibilities'])==canon(b['eligibilities']) and a['domain']==b['domain'])
    held=sources()
    with tempfile.TemporaryDirectory(prefix='l06-panel-survey-') as td:
        root=Path(td)
        for rel,buf in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(buf)
        tr=actual(root,q['delivery'],T);reports=[actual(root,q[k+'_survey'],O) for k in ('before','after')]
        for rel,buf in held:need((root/rel).read_bytes()==buf)
    sides={k:side(q['delivery']['request'],tr,q[k+'_survey']['request'],r,k,q[k+'_links']) for k,r in zip(('before','after'),reports)}
    x,y=sides['before'],sides['after'];delta={}
    for k in ('linked_included_complete','linked_conforming_complete'):
        p,r=x[k],y[k];delta[k]=dict(numerator_delta=r['numerator']-p['numerator'],denominator_delta=r['denominator']-p['denominator'],ratio_delta=str(Fraction(r['ratio'])-Fraction(p['ratio'])) if p['ratio'] is not None and r['ratio'] is not None else None)
    return dict(schema='pocket.lattice.l06.panel_survey_delivery_reconciliation.v1',request_sha256=sha(canon(q)),delivery_stdout_sha256=q['delivery']['stdout_sha256'],before_survey_stdout_sha256=q['before_survey']['stdout_sha256'],after_survey_stdout_sha256=q['after_survey']['stdout_sha256'],sides=sides,metric_deltas=delta,scope='Synthetic explicit same-side typed row handoff only; distinct panel and survey denominators, no inference from unreceived rows or survey-only residual.',identity_inferred=False,population_inference_performed=False,raw_rows_disclosed=False,raw_ordinals_disclosed=False,selection_performed=False,authorization_granted=False)
def main():
    try:
        need(len(sys.argv)==1);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);out=canon(audit(parse(raw)))+b'\n';need(len(out)<=1048576);sys.stdout.buffer.write(out);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_PANEL_SURVEY_RECONCILIATION"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
