"""Fixed synthetic receipt compiler for explicit survey and panel denominator bridge."""
import hashlib,json,math,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=[["portable_lattice/l10/partition-horizon-denominator-bridge/denominator_bridge.py",14575,"e3b26b80ee3b97a5ec349c77d591c62d769bb3a5de95b141553926d55cd48eaa"],["portable_lattice/l10/disposition-partition-rollup/partition_rollup.py",10822,"1dda8b6615f59689d31266c5de561c9f3810f44f4c9556ab14ae5318dd11838e"],["portable_lattice/l10/disposition-report-reconciliation/disposition_report.py",13618,"2f144b2a380e21aa77afd236871381bd5522f8f58d70371caaef6710902ca71c"],["portable_lattice/l10/response-field-availability/response_availability.py",9585,"f8c92e3417e65e383b4dc79022b8f56915b5b581f6d1dd870284a2a8c9231ffd"],["portable_lattice/l10/survey_flow.py",6051,"de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d"],["portable_lattice/l06/missingness.py",6459,"ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7"],["portable_lattice/l12/shared-horizon-reporting-contract/horizon_contract.py",10128,"e9de30d09ab83d1b4f9c41f0349d834017b71ab0a310050dd8d162eded1f86e2"],["portable_lattice/l12/stratified-panel-coverage-contract/coverage_contract.py",10322,"9a44871ad3fb187998b22fd2058db1fe1be9f3105a44c03f711f74d1daefa34c"],["portable_lattice/l12/balanced/balanced_panel.py",10419,"c88a71e57ecc8321f39381252f5ae81e34e49307958199a4abebdf4562cee2b1"],["portable_lattice/l12/attrition.py",4857,"036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427"]]
Q,SP,O,A,S,M,PP,N=[x[0] for x in PINS[:8]]
SLIMIT=5*(3*1048576+4096)+32768;PLIMIT=2*1048576+4096;LIMIT=4*1048576
# Only internal literal stage names and exact paths; no caller path/engine selection.
STAGES={
 'survey_flow':(S,1048576,1048576,120,'pocket.lattice.l10.survey_flow.v1'),
 'missingness':(M,1048576,1048576,120,'pocket.lattice.l06.missingness_cooccurrence.v1'),
 'response_availability':(A,2*1048576+4096,65536,120,'pocket.lattice.l10.response_field_availability.v1'),
 'disposition_report':(O,3*1048576+4096,65536,240,'pocket.lattice.l10.disposition_report_reconciliation.v1'),
 'survey_partition':(SP,SLIMIT,1048576,650,'pocket.lattice.l10.disposition_partition_rollup.v1'),
 'panel_coverage':(N,1048576,262144,240,'pocket.lattice.l12.stratified_panel_coverage_contract.v1'),
 'panel_horizon':(PP,PLIMIT,262144,520,'pocket.lattice.l12.shared_horizon_reporting_contract.v1'),
 'denominator_bridge':(Q,SLIMIT+PLIMIT+32768,1048576,1250,'pocket.lattice.l10.partition_horizon_denominator_bridge.v1'),
}
class PinError(ValueError):pass
def need(x):
    if not x:raise ValueError('INVALID_RECEIPT_COMPILER')
def exact(x,ks):need(type(x) is dict and set(x)==set(ks))
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def pairs(xs):
    d={}
    for k,v in xs:need(k not in d);d[k]=v
    return d
def integer(s):need(len(s)<=17);v=int(s);need(abs(v)<2**53);return v
def real(s):need(len(s)<=620);v=float(s);need(math.isfinite(v));return v
def bad(_):raise ValueError('INVALID_NUMBER')
def parse(b):return json.loads(b.decode('utf-8','strict'),object_pairs_hook=pairs,parse_int=integer,parse_float=real,parse_constant=bad)
def pins():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        try:
            if p.is_symlink() or p.parent.is_symlink():raise PinError()
            with p.open('rb') as f:b=f.read(n+1)
        except OSError:raise PinError() from None
        if len(b)!=n or sha(b)!=h:raise PinError()
        out.append((rel,b))
    return out
def actual(root,stage,scope,q,ledger):
    entry,icap,ocap,timeout,schema=STAGES[stage];raw=canon(q);need(len(raw)<=icap);ih=sha(raw)
    p=subprocess.run([sys.executable,'-I','-B',str(root/entry)],cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},input=raw,capture_output=True,timeout=timeout)
    need(p.returncode==0 and not p.stderr and len(p.stdout)<=ocap)
    v=parse(p.stdout);need(v['schema']==schema)
    if stage in ('survey_flow','missingness'):
        # Legacy producer format includes default JSON separators and final LF.
        need((json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False)+'\n').encode('ascii')==p.stdout and v['observation_only'] is True)
    else:
        need(canon(v)+b'\n'==p.stdout)
        key='request_sha256' if stage in ('panel_coverage','panel_horizon') else 'input_sha256'
        need(v[key]==ih)
    if stage=='response_availability':
        need(v['survey_stdout_sha256']==q['survey']['stdout_sha256'] and v['analysis_stdout_sha256']==q['analysis']['stdout_sha256'] and v['explicit_bijection_verified'] is True)
    elif stage=='disposition_report':
        need(v['availability_stdout_sha256']==q['availability_stdout_sha256'] and v['survey_stdout_sha256']==q['availability_request']['survey']['stdout_sha256'] and v['analysis_stdout_sha256']==q['availability_request']['analysis']['stdout_sha256'])
        rep=q['report'];need(v['claimed_domain_count']==rep['claimed_domain_count'] and canon(v['claimed_disposition_matrix'])==canon(rep['claimed_disposition_matrix']) and [dict(metric=x['metric'],**x['claimed']) for x in v['metric_results']]==rep['metric_claims'] and v['report_modified'] is False)
    elif stage=='survey_partition':
        need(v['parent_stdout_sha256']==q['parent']['stdout_sha256'] and v['cohort_stdout_sha256']==[x['stdout_sha256'] for x in q['cohorts']] and v['exact_disjoint_dual_ordinal_coverage'] is True and v['exact_typed_commuting_projection'] is True and v['report_modified'] is False)
    elif stage=='panel_horizon':
        need(v['left_stdout_sha256']==q['left']['stdout_sha256'] and v['right_stdout_sha256']==q['right']['stdout_sha256'])
    elif stage=='denominator_bridge':
        need(v['survey_stdout_sha256']==q['survey']['stdout_sha256'] and v['panel_stdout_sha256']==q['panel']['stdout_sha256'] and v['complete_margins_reconciled'] is True)
        need(all(v[k] is False for k in ('raw_rows_disclosed','raw_link_ordinals_disclosed','identity_inferred','actual_eligibility_inferred','dropout_inferred','population_inference_verified','selection_performed')))
    digest=sha(p.stdout);ledger.append(dict(stage=stage,scope=scope,input_sha256=ih,stdout_sha256=digest,stdout_bytes=len(p.stdout)))
    return dict(request=q,stdout_sha256=digest),v
def report_scope(x):
    exact(x,('eligibilities','domain','claimed_domain_count','claimed_disposition_matrix','metric_claims'))
    return canon([x['eligibilities'],x['domain'],[m['metric'] for m in x['metric_claims']]])
def validate(q):
    exact(q,('survey','panel','links'));s=q['survey'];p=q['panel']
    exact(s,('records','rows','columns','ordinal_pairs','parent_report','cohorts'));exact(p,('roster','waves','records','strata','left','right','contract'))
    rs,rows,cols,ps,cs=[s[k] for k in ('records','rows','columns','ordinal_pairs','cohorts')]
    need(type(rs) is list and type(rows) is list and len(rs)==len(rows)<=256 and type(cols) is list and 1<=len(cols)<=8 and type(ps) is list and len(ps)==len(rs) and type(cs) is list and 2<=len(cs)<=4)
    n=len(rs);rel={};av=set()
    for x in ps:
        exact(x,('survey','analysis'));i,j=x['survey'],x['analysis'];need(type(i) is int and type(j) is int and 0<=i<n and 0<=j<n and i not in rel and j not in av);rel[i]=j;av.add(j)
    need(set(rel)==av==set(range(n)));seen_s=set();seen_a=set();maps=[]
    scope=report_scope(s['parent_report'])
    for x in cs:
        exact(x,('survey_ordinals','analysis_ordinals','report'));sm,am=x['survey_ordinals'],x['analysis_ordinals'];need(type(sm) is list and type(am) is list and len(sm)==len(am) and len(sm)<=n and report_scope(x['report'])==scope)
        for m,seen in ((sm,seen_s),(am,seen_a)):
            for j in m:need(type(j) is int and 0<=j<n and j not in seen);seen.add(j)
        local={j:i for i,j in enumerate(am)};need(all(rel[i] in local for i in sm))
        maps.append([dict(survey=i,analysis=local[rel[j]]) for i,j in enumerate(sm)])
    need(seen_s==seen_a==set(range(n)))
    for k in ('left','right'):exact(p[k],('selected_waves','wave_contracts'))
    roster=p['roster'];ls=q['links'];need(type(roster) is list and len(roster)<=256 and type(ls) is list and len(ls)<=min(n,len(roster)))
    seen_s=set();seen_a=set()
    for x in ls:
        exact(x,('survey_ordinal','roster_ordinal'));i,j=x['survey_ordinal'],x['roster_ordinal'];need(type(i) is int and type(j) is int and 0<=i<n and 0<=j<len(roster) and i not in seen_s and j not in seen_a);seen_s.add(i);seen_a.add(j)
    return maps
def audit(q):
    maps=validate(q);held=pins();s=q['survey'];p=q['panel'];ledger=[];claims=[sha(canon(s['parent_report']))]+[sha(canon(x['report'])) for x in s['cohorts']]
    with tempfile.TemporaryDirectory(prefix='l10-r-reviewed-') as td:
        root=Path(td)
        for rel,b in held:
            f=root/rel;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
        def one(rs,rows,ordinals,report,scope):
            a,_=actual(root,'survey_flow',scope,dict(records=rs),ledger);m,_=actual(root,'missingness',scope,dict(rows=rows,columns=s['columns']),ledger)
            av=dict(survey=a,analysis=m,ordinal_pairs=ordinals);v,_=actual(root,'response_availability',scope,av,ledger)
            return actual(root,'disposition_report',scope,dict(availability_request=av,availability_stdout_sha256=v['stdout_sha256'],report=report),ledger)[0]
        parent=one(s['records'],s['rows'],s['ordinal_pairs'],s['parent_report'],'parent');co=[]
        for i,x in enumerate(s['cohorts']):
            sm,am=x['survey_ordinals'],x['analysis_ordinals'];z=one([s['records'][j] for j in sm],[s['rows'][j] for j in am],maps[i],x['report'],i)
            co.append(dict(**z,survey_ordinals=sm,analysis_ordinals=am))
        sv,_=actual(root,'survey_partition',None,dict(parent=parent,cohorts=co),ledger)
        base={k:p[k] for k in ('roster','waves','records','strata')}
        left,_=actual(root,'panel_coverage','left',dict(base,**p['left']),ledger);right,_=actual(root,'panel_coverage','right',dict(base,**p['right']),ledger)
        pn,_=actual(root,'panel_horizon',None,dict(left=left,right=right,contract=p['contract']),ledger)
        assembled=dict(survey=sv,panel=pn,links=q['links']);z,r=actual(root,'denominator_bridge',None,assembled,ledger)
        for rel,b in held:need((root/rel).read_bytes()==b)
    need(len(ledger)==4*(1+len(co))+5 and len(ledger)<=25)
    return dict(schema='pocket.lattice.l10.partition_horizon_receipt_compiler.v1',input_sha256=sha(canon(q)),assembled_q_input_sha256=sha(canon(assembled)),q_stdout_sha256=z['stdout_sha256'],q_report=r,claims_sha256=claims,stage_ledger=ledger,direct_stage_count=len(ledger),raw_envelope_emitted=False,raw_rows_disclosed=False,claims_modified=False,identity_inferred=False,selection_performed=False,actual_eligibility_inferred=False,population_inference_verified=False)
def main():
    try:
        need(len(sys.argv)==1);b=sys.stdin.buffer.read(LIMIT+1);need(len(b)<=LIMIT);q=parse(b);need(len(canon(q))<=LIMIT)
        out=canon(audit(q))+b'\n';need(len(out)<=1048576);sys.stdout.buffer.write(out);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_RECEIPT_COMPILER"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
