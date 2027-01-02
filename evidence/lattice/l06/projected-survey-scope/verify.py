"""Fixed synthetic cross-family proof: projected scope does not establish common source."""
import copy, hashlib, importlib.util, json, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PINS=json.loads((ROOT/'SOURCE_PINS.json').read_text())
def wire(o):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
for p in PINS:
 f=ROOT/p['path'];b=f.read_bytes()
 assert f.is_file() and not f.is_symlink() and len(b)==p['size'] and sha(b)==p['sha256']
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,ROOT/path)
 m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
pivot=load('fixed_native_pivot','portable_pepe/native_data/typed_pivot.py')
unpivot=load('fixed_native_unpivot','portable_pepe/native_data/typed_unpivot.py')
paths={'admission':'portable_lattice/l06/projected-observation/admit.py','survey':'portable_lattice/l10/survey_flow.py'}
calls=[]
def pure(stage,fn,q):
 o=fn(q);calls.append(dict(stage=stage,request_sha256=sha(wire(q)),output_sha256=sha(wire(o)),exit=0));return o
def cli(stage,q,code=0):
 r=subprocess.run([sys.executable,'-I','-B',str(ROOT/paths[stage])],input=wire(q),cwd=ROOT,env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONHASHSEED':'0'},capture_output=True,timeout=30)
 assert r.returncode==code and (bool(r.stdout),bool(r.stderr))==((True,False) if not code else (False,True))
 calls.append(dict(stage=stage,request_sha256=sha(wire(q)),output_sha256=sha(r.stdout),stderr_sha256=sha(r.stderr),exit=code));return r.stdout
a=[dict(id='a',eligibility='eligible',invited=True,response_status='complete'),dict(id='b',eligibility='eligible',invited=True,response_status='partial')]
b=copy.deepcopy(a);b[1]['eligibility']='ineligible'
needed=['id','eligibility','invited','response_status']
def project(rows,fields):
 params=dict(zip(('row_field','column_field','value_field'),fields))
 o=pure('pivot',pivot.evaluate,dict(params,records=rows))
 p=dict(params,**{k:o[k] for k in ('row_axis','column_axis','cells','source_rows')})
 q=dict(projection=p,projection_sha256=sha(wire(p)),columns=needed)
 report=cli('admission',q);r=json.loads(report)
 assert r['admitted_columns']==[c for c in needed if c in fields]
 assert r['withheld_columns']==[c for c in needed if c not in fields]
 assert r['full_original_scope_verified'] is False
 recover=pure('unpivot',unpivot.evaluate,p)['records']
 assert wire(recover)==wire([{k:x[k] for k in fields} for x in rows])
 return q,report,r,recover
status_fields=['id','invited','response_status'];elig_fields=['id','invited','eligibility']
sa=project(a,status_fields);sb=project(b,status_fields)
ea=project(a,elig_fields);eb=project(b,elig_fields)
assert sa[1]==sb[1] and sa[3]==sb[3] and ea[1]!=eb[1] # digest binds different projected eligibility
assert set(sa[2]['admitted_columns'])|set(ea[2]['admitted_columns'])==set(needed)
def scope_gate(s,e):
 # Fixed evidence harness, not a product authenticator. No common-original identity is supplied by either receipt.
 assert (set(s[2]['admitted_columns'])|set(e[2]['admitted_columns']))==set(needed)
 before=len(calls)
 result=dict(qualified=False,reason='common_original_identity_unestablished',survey_report=None)
 assert len(calls)==before
 return result
withheld=[scope_gate(sa,ea),scope_gate(sa,eb)]
def join(s,e):
 # Synthetic counterexample only; a naive join can return valid records, not prove common source.
 assert [x['id'] for x in s[3]]==[x['id'] for x in e[3]]
 assert all(x['invited']==y['invited'] for x,y in zip(s[3],e[3]))
 return [dict(x,eligibility=y['eligibility']) for x,y in zip(s[3],e[3])]
def survey(rows):
 r=cli('survey',{'records':rows});o=json.loads(r)
 n=sum(x['eligibility']=='eligible' for x in rows);k=sum(x['eligibility']=='eligible' and x['invited'] and x['response_status']=='complete' for x in rows)
 q=o['fractions']['eligible_complete'];assert (q['numerator'],q['denominator'])==(k,n)
 return r,q
direct_a,qa=survey(a);direct_b,qb=survey(b)
naive_a,na=survey(join(sa,ea));naive_b,nb=survey(join(sa,eb))
assert direct_a==naive_a and direct_b==naive_b and qa['ratio']=='1/2' and qb['ratio']=='1'
cli('survey',{'records':sa[3]},2)
bad=copy.deepcopy(sa[0]);bad['projection_sha256']='0'*64;cli('admission',bad,2)
empty,qe=survey([]);assert qe==dict(numerator=0,denominator=0,ratio=None)
print(wire(dict(schema='lattice.evidence.projected_survey_scope.v1',same_status_projection=True,union_covers_required_labels=True,aligned_ids_and_invitation=True,withheld=withheld,direct_original_ratios=[qa,qb],naive_counterexample_matches_each_original=True,empty_ratio=qe,calls=calls,product_credit=0,host_or_deployment_verified=False)).decode())
