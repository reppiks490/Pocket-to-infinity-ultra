"""Fixed synthetic V/R common-survey receipt acceptance; no inferred panel links."""
import copy,hashlib,json,os,pathlib,subprocess,sys,tempfile
V='portable_lattice/l06/panel-survey-input-compiler/compile_input.py'
R='portable_lattice/l10/partition-horizon-receipt-compiler/receipt_compiler.py'
VF='portable_lattice/l06/panel-survey-input-compiler/swap.json'
VE='portable_lattice/l06/panel-survey-input-compiler/swap.expected.json'
RF='portable_lattice/l10/partition-horizon-receipt-compiler/matched.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def run():
 d=pathlib.Path(__file__).resolve().parent;root=d.parents[3]
 manifest=(d/'SOURCE_PINS.json').read_bytes();pre=(d/'PREREGISTRATION.json').read_bytes()
 assert sha(manifest)=='125a3383f70ac629d7308d60cffbc62a4b5e2bf7713d1d65d6a113bacf607be2' and sha(pre)=='e0b7c964ae6bc5c4160312e3e00bec4d4c88901cdfeaf42e8327ba8011307175'
 pins=json.loads(manifest);held={}
 for x in pins['runtime']+pins['fixtures']:
  p=pathlib.PurePosixPath(x['path']);assert p.parts[0]=='portable_lattice' and not p.is_absolute() and '..' not in p.parts
  f=root/x['path'];assert not f.is_symlink();b=f.read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['blob'];held[x['path']]=b
 assert len(held)==21 and len(pins['runtime'])==18
 src=json.loads(held[VF]);template=json.loads(held[RF]);env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'}
 def adapt(side):
  s=src[side+'_survey'];rs=s['survey_request']['records'];rows=s['analysis_request']['rows'];columns=s['analysis_request']['columns'];pairs=s['ordinal_pairs']
  assert len(rs)==len(rows)==2 and [r['response_status'] for r in rs]==['complete','partial'] and all(r['eligibility']=='eligible' and r['invited'] for r in rs)
  assert all(all(c in row and row[c] is not None for c in columns) for row in rows)
  perm={x['survey']:x['analysis'] for x in pairs};assert set(perm)==set(perm.values())=={0,1}
  co=[]
  for i,status in enumerate(('complete','partial')):
   r=copy.deepcopy(s['report']);m={k:{a:0 for a in v} for k,v in r['claimed_disposition_matrix'].items()};m[status]['all_observed']=1
   r.update(claimed_domain_count=1,claimed_disposition_matrix=m,metric_claims=[{'metric':'complete_over_domain','numerator':int(status=='complete'),'denominator':1,'ratio':str(int(status=='complete'))}])
   co.append({'survey_ordinals':[i],'analysis_ordinals':[perm[i]],'report':r})
  return {'survey':{'records':rs,'rows':rows,'columns':columns,'ordinal_pairs':pairs,'parent_report':s['report'],'cohorts':co},'panel':copy.deepcopy(template['panel']),'links':[]}
 with tempfile.TemporaryDirectory(prefix='lattice-v-r-') as tmp:
  local=pathlib.Path(tmp)
  for x in pins['runtime']:
   f=local/x['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(held[x['path']])
  def actual(entry,q):
   assert entry in (V,R);raw=q if isinstance(q,bytes) else canon(q);z=subprocess.run([sys.executable,'-I','-B',str(local/entry)],cwd=local,env=env,input=raw,capture_output=True,timeout=400)
   assert z.returncode==0 and not z.stderr,(entry,z.returncode,z.stderr)
   x=json.loads(z.stdout);assert canon(x)+b'\n'==z.stdout
   return x,z.stdout
  v,vb=actual(V,held[VF]);assert vb==held[VE] and not v['raw_intermediates_emitted'] and not v['identity_inferred']
  cross={};qrep={}
  for side in ('before','after'):
   q=adapt(side);r,rb=actual(R,q);u=r['q_report'];assert u['linked_summary']['linked_count']==0 and u['unmatched_survey_count']==2 and u['unmatched_panel_count']==2
   assert u['survey_report_match']['parent_report_matches'] and u['survey_report_match']['all_cohort_reports_match']
   assert all(u[k] is False for k in ('raw_rows_disclosed','identity_inferred','raw_link_ordinals_disclosed','population_inference_verified','selection_performed'))
   same=[]
   for a,b in (('survey_flow','survey_flow'),('missingness','missingness'),('availability','response_availability'),('disposition','disposition_report')):
    x=next(x for x in v['stages'] if x['stage']==side+'_'+a);y=next(x for x in r['stage_ledger'] if x['stage']==b and x['scope']=='parent')
    assert all(x[k]==y[k] for k in ('input_sha256','stdout_sha256','stdout_bytes')),(side,a)
    same.append({'stage':a,**{k:x[k] for k in ('input_sha256','stdout_sha256','stdout_bytes')}})
   cross[side]=same;qrep[side]={'request_sha256':sha(canon(q)),'stdout_sha256':sha(rb),'linked_count':0,'unmatched_survey_count':2,'unmatched_panel_count':2,'report_match':u['survey_report_match'],'parent_claims_sha256':r['claims_sha256'][0]}
  assert cross['before'][:2]==cross['after'][:2] and all(x['stdout_sha256']!=y['stdout_sha256'] for x,y in zip(cross['before'][2:],cross['after'][2:]))
  assert qrep['before']['parent_claims_sha256']==qrep['after']['parent_claims_sha256']
  bad=adapt('after');assert [x['analysis_ordinals'] for x in bad['survey']['cohorts']]==[[1],[0]]
  bad['survey']['cohorts'][0]['analysis_ordinals']=[0];bad['survey']['cohorts'][1]['analysis_ordinals']=[1]
  z=subprocess.run([sys.executable,'-I','-B',str(local/R)],cwd=local,env=env,input=canon(bad),capture_output=True,timeout=400)
  assert z.returncode==2 and not z.stdout and z.stderr==b'{"error":"INVALID_RECEIPT_COMPILER"}\n'
  for x in pins['runtime']:assert (local/x['path']).read_bytes()==held[x['path']]
  assert {str(x.relative_to(local)) for x in local.rglob('*') if x.is_file()}=={x['path'] for x in pins['runtime']}
 for n,b in held.items():assert (root/n).read_bytes()==b
 result={'schema':'lattice.l06.v-r-common-survey-interop.v1','source_pin_manifest_sha256':sha(manifest),'preregistration_sha256':sha(pre),'V_stdout_sha256':sha(vb),'shared_stage_evidence':cross,'R_consumer_summaries':qrep,'negative':{'case':'noncommuting explicit after analytic cohort map','exit':z.returncode,'stdout_bytes':0,'stderr':z.stderr.decode()},'pre_post_exact':True,'new_functional_credit':0,'scope':'Actual V and R fixed compiler stage correspondence on same literal synthetic survey, distinct unrelated panel sources with explicit zero R links; no identity or population inference.'}
 print(canon(result).decode('ascii'))
if __name__=='__main__':run()
