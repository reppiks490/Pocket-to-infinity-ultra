"""Fixed synthetic panel/survey input compiler; actual original producer receipts."""
import hashlib,json,math,os,subprocess,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l06/quality-contract-regression/regression.py', 10899, '99ddd7b20335371f1fac6cf922f4456efee7fd7f6b3643e137c9073e98d5e2c7'), ('portable_lattice/l06/ordinal-stratum-quality-contract/quality_contract.py', 8651, '1057879e808120c12310721669582f02d8ec2c05c26c68bf909e534a142c1c37'), ('portable_lattice/l06/missingness.py', 6459, 'ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7'), ('portable_lattice/l01/schema_drift.py', 6188, 'ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9'), ('portable_lattice/l12/panel-reporting-regression/panel_regression.py', 10956, '6f629d02ac04932add7e34dae451b695c5bedbf7ec73626dbbfe6e2921fdc67f'), ('portable_lattice/l12/stratified-panel-coverage-contract/coverage_contract.py', 10322, '9a44871ad3fb187998b22fd2058db1fe1be9f3105a44c03f711f74d1daefa34c'), ('portable_lattice/l12/balanced/balanced_panel.py', 10419, 'c88a71e57ecc8321f39381252f5ae81e34e49307958199a4abebdf4562cee2b1'), ('portable_lattice/l12/attrition.py', 4857, '036540b91bf501e853363fd10a128d40b427af7064208d80e003a787409b4427'), ('portable_lattice/l06/panel-observed-delivery-quality/delivery_quality.py', 12754, '47a08423664541d2ddb780bd2274a5bdea9e1de2a13b082a68a47f4c8c63b4bf'), ('portable_lattice/l10/response-field-availability/response_availability.py', 9585, 'f8c92e3417e65e383b4dc79022b8f56915b5b581f6d1dd870284a2a8c9231ffd'), ('portable_lattice/l10/survey_flow.py', 6051, 'de6f35043d1be235e4e1d0e700ddac82a908e9851766ac534fb3b5b28291db5d'), ('portable_lattice/l10/disposition-report-reconciliation/disposition_report.py', 13618, '2f144b2a380e21aa77afd236871381bd5522f8f58d70371caaef6710902ca71c'), ('portable_lattice/l06/panel-survey-delivery-reconciliation/reconcile.py', 13826, '647abbfc128ff129cf1d40464d5fb1d4faa8a37c14d45a64382877d30329e3e4'))
MIB=1048576;LIMIT=10*MIB+65536;U_CAP=2*(2*MIB+4096)+16384+2*(3*MIB+4096)+32768
# Fixed sequence and literal entrypoints only. The caller never supplies a
# stage name, path, argv, digest, or executable.
R='portable_lattice/l06/ordinal-stratum-quality-contract/quality_contract.py'
S='portable_lattice/l06/quality-contract-regression/regression.py'
N='portable_lattice/l12/stratified-panel-coverage-contract/coverage_contract.py'
O_PANEL='portable_lattice/l12/panel-reporting-regression/panel_regression.py'
T='portable_lattice/l06/panel-observed-delivery-quality/delivery_quality.py'
SF='portable_lattice/l10/survey_flow.py'
MS='portable_lattice/l06/missingness.py'
M='portable_lattice/l10/response-field-availability/response_availability.py'
O='portable_lattice/l10/disposition-report-reconciliation/disposition_report.py'
U='portable_lattice/l06/panel-survey-delivery-reconciliation/reconcile.py'
SPECS=(
 ('quality_before',R,'pocket.lattice.l06.ordinal_stratum_quality_contract.v1','request_sha256',MIB,120),
 ('quality_after',R,'pocket.lattice.l06.ordinal_stratum_quality_contract.v1','request_sha256',MIB,120),
 ('quality_regression',S,'pocket.lattice.l06.quality_contract_regression.v1','request_sha256',2*MIB+4096,180),
 ('panel_before',N,'pocket.lattice.l12.stratified_panel_coverage_contract.v1','request_sha256',MIB,120),
 ('panel_after',N,'pocket.lattice.l12.stratified_panel_coverage_contract.v1','request_sha256',MIB,120),
 ('panel_regression',O_PANEL,'pocket.lattice.l12.panel_reporting_regression.v1','request_sha256',2*MIB+4096,600),
 ('delivery',T,'pocket.lattice.l06.panel_observed_delivery_quality.v1','request_sha256',2*(2*MIB+4096)+16384,1200),
 ('before_survey_flow',SF,'pocket.lattice.l10.survey_flow.v1',None,MIB,60),
 ('before_missingness',MS,'pocket.lattice.l06.missingness_cooccurrence.v1',None,MIB,60),
 ('before_availability',M,'pocket.lattice.l10.response_field_availability.v1','input_sha256',2*MIB+4096,180),
 ('before_disposition',O,'pocket.lattice.l10.disposition_report_reconciliation.v1','input_sha256',3*MIB+4096,240),
 ('after_survey_flow',SF,'pocket.lattice.l10.survey_flow.v1',None,MIB,60),
 ('after_missingness',MS,'pocket.lattice.l06.missingness_cooccurrence.v1',None,MIB,60),
 ('after_availability',M,'pocket.lattice.l10.response_field_availability.v1','input_sha256',2*MIB+4096,180),
 ('after_disposition',O,'pocket.lattice.l10.disposition_report_reconciliation.v1','input_sha256',3*MIB+4096,240),
 ('reconciliation',U,'pocket.lattice.l06.panel_survey_delivery_reconciliation.v1','request_sha256',U_CAP,1800),
)
class PinError(ValueError):pass
class StageError(ValueError):
    def __init__(self,stage):self.stage=stage
def need(x):
    if not x:raise ValueError('INVALID_COMPILER_INPUT')
def keys(x,k):need(type(x)is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(ps):
    d={}
    for k,v in ps:need(k not in d);d[k]=v
    return d
def integer(s):need(s!='-0' and len(s)<=17);v=int(s);need(abs(v)<=2**53-1);return v
def real(s):need(len(s)<=512);v=float(s);need(math.isfinite(v));return v
def bad(_):raise ValueError('INVALID_NUMBER')
def parse(raw):return json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=bad)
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
def validate(q):
    keys(q,('quality','panel','selected_wave_ordinal','pair_map','before_panel_links','after_panel_links','delivery_contract','before_survey','after_survey','before_survey_links','after_survey_links'))
    for name,ks in [('quality',('rows','columns','strata')),('panel',('roster','waves','selected_waves','records','strata','wave_contracts'))]:
        keys(q[name],('before','after','stratum_pairs'))
        for side in ('before','after'):keys(q[name][side],ks);need(len(canon(q[name][side]))<=MIB)
    for side in ('before','after'):
        x=q[side+'_survey'];keys(x,('survey_request','analysis_request','ordinal_pairs','report'));keys(x['survey_request'],('records',));keys(x['analysis_request'],('rows','columns'))
        need(len(canon(x['survey_request']))<=MIB and len(canon(x['analysis_request']))<=MIB)
        need(type(x['survey_request']['records'])is list and type(x['analysis_request']['rows'])is list and len(x['survey_request']['records'])==len(x['analysis_request']['rows'])<=256)
    need(len(canon(q))<=LIMIT)
def run(root,ledger,stage,q,deadline,bindings):
    # Sequence is predefined by the fixed compiler; stage is a private literal.
    name,path,schema,dkey,cap,timeout=SPECS[len(ledger)]
    need(stage==name)
    try:
        b=canon(q);need(len(b)<=cap and path in {x[0] for x in PINS})
        remaining=deadline-time.monotonic();need(remaining>0)
        r=subprocess.run([sys.executable,'-I','-B',str(root/path)],input=b,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},capture_output=True,timeout=min(timeout,remaining))
        need(r.returncode==0 and not r.stderr and len(r.stdout)<=MIB)
        v=parse(r.stdout);need(type(v)is dict and v['schema']==schema)
        # Historical leaf CLIs print default spaced JSON; hash actual original
        # bytes including LF, and validate the exact serialization they emit.
        wire=(json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False).encode('ascii') if dkey is None else canon(v))+b'\n'
        need(wire==r.stdout)
        if dkey is not None:need(v[dkey]==sha(b))
        need(all(canon(v[k])==canon(x) for k,x in bindings.items()))
        ledger.append(dict(stage=name,input_sha256=sha(b),stdout_sha256=sha(r.stdout),stdout_bytes=len(r.stdout)))
        return dict(request=q,stdout_sha256=sha(r.stdout)),v
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):raise StageError(name) from None
def audit(q):
    validate(q);held=sources();ledger=[];deadline=time.monotonic()+3600
    with tempfile.TemporaryDirectory(prefix='l06-fixed-input-compiler-') as td:
        root=Path(td)
        for rel,b in held:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        a=q['quality'];b=q['panel']
        ra,_=run(root,ledger,'quality_before',a['before'],deadline,{'row_count':len(a['before']['rows'])})
        rb,_=run(root,ledger,'quality_after',a['after'],deadline,{'row_count':len(a['after']['rows'])})
        s,_=run(root,ledger,'quality_regression',dict(before=ra,after=rb,stratum_pairs=a['stratum_pairs']),deadline,{'before_stdout_sha256':ra['stdout_sha256'],'after_stdout_sha256':rb['stdout_sha256']})
        na,_=run(root,ledger,'panel_before',b['before'],deadline,{'roster_count':len(b['before']['roster']),'record_count':len(b['before']['records'])})
        nb,_=run(root,ledger,'panel_after',b['after'],deadline,{'roster_count':len(b['after']['roster']),'record_count':len(b['after']['records'])})
        o,_=run(root,ledger,'panel_regression',dict(before=na,after=nb,stratum_pairs=b['stratum_pairs']),deadline,{'before_stdout_sha256':na['stdout_sha256'],'after_stdout_sha256':nb['stdout_sha256']})
        t,_=run(root,ledger,'delivery',dict(quality=s,panel=o,selected_wave_ordinal=q['selected_wave_ordinal'],pair_map=q['pair_map'],before_links=q['before_panel_links'],after_links=q['after_panel_links'],contract=q['delivery_contract']),deadline,{'quality_stdout_sha256':s['stdout_sha256'],'panel_stdout_sha256':o['stdout_sha256'],'selected_wave_ordinal':q['selected_wave_ordinal']})
        surveys=[]
        for side in ('before','after'):
            x=q[side+'_survey'];sq=x['survey_request'];aq=x['analysis_request']
            sf,_=run(root,ledger,side+'_survey_flow',sq,deadline,{'total_records':len(sq['records']),'observation_only':True})
            ms,_=run(root,ledger,side+'_missingness',aq,deadline,{'row_count':len(aq['rows']),'columns':aq['columns'],'observation_only':True})
            m,_=run(root,ledger,side+'_availability',dict(survey=sf,analysis=ms,ordinal_pairs=x['ordinal_pairs']),deadline,{'survey_stdout_sha256':sf['stdout_sha256'],'analysis_stdout_sha256':ms['stdout_sha256'],'row_count':len(aq['rows'])})
            z,_=run(root,ledger,side+'_disposition',dict(availability_request=m['request'],availability_stdout_sha256=m['stdout_sha256'],report=x['report']),deadline,{'availability_stdout_sha256':m['stdout_sha256'],'survey_stdout_sha256':sf['stdout_sha256'],'analysis_stdout_sha256':ms['stdout_sha256']})
            surveys.append(z)
        assembled=dict(delivery=t,before_survey=surveys[0],after_survey=surveys[1],before_links=q['before_survey_links'],after_links=q['after_survey_links'])
        u,report=run(root,ledger,'reconciliation',assembled,deadline,{'delivery_stdout_sha256':t['stdout_sha256'],'before_survey_stdout_sha256':surveys[0]['stdout_sha256'],'after_survey_stdout_sha256':surveys[1]['stdout_sha256'],'raw_rows_disclosed':False,'raw_ordinals_disclosed':False,'identity_inferred':False,'population_inference_performed':False,'selection_performed':False,'authorization_granted':False})
        for rel,b in held:need((root/rel).read_bytes()==b)
    need(len(ledger)==len(SPECS)==16)
    return dict(schema='pocket.lattice.l06.panel_survey_input_compiler.v1',request_sha256=sha(canon(q)),compiled_U_request_sha256=sha(canon(assembled)),U_stdout_sha256=u['stdout_sha256'],direct_producer_call_count=16,stages=ledger,report=report,scope='Fixed supplied synthetic leaf input and explicit policies/claims/links, only actual original receipt envelope insertion. No inferred identity, policy, source truth or repair.',raw_intermediates_emitted=False,claims_modified=False,identity_inferred=False,selection_performed=False,authorization_granted=False)
def main():
    try:
        need(len(sys.argv)==1);raw=sys.stdin.buffer.read(LIMIT+1);need(len(raw)<=LIMIT);out=canon(audit(parse(raw)))+b'\n';need(len(out)<=MIB);sys.stdout.buffer.write(out);return 0
    except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except StageError as e:print(canon(dict(error='COMPILER_STAGE_REFUSED',stage=e.stage)).decode('ascii'),file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,RecursionError,OverflowError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_COMPILER_INPUT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
