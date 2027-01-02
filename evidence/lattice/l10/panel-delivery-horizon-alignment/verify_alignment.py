"""Fixed synthetic two-domain V/R receipt alignment; no inferred identity."""
import collections,copy,hashlib,json,os,pathlib,subprocess,sys,tempfile
V='portable_lattice/l06/panel-survey-input-compiler/compile_input.py'
R='portable_lattice/l10/partition-horizon-receipt-compiler/receipt_compiler.py'
VF='portable_lattice/l06/panel-survey-input-compiler/swap.json'
RF='portable_lattice/l10/partition-horizon-receipt-compiler/matched.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def run():
 d=pathlib.Path(__file__).resolve().parent;root=d.parents[3]
 manifest=(d/'SOURCE_PINS.json').read_bytes();pre=(d/'PREREGISTRATION.json').read_bytes()
 assert sha(manifest)=='125a3383f70ac629d7308d60cffbc62a4b5e2bf7713d1d65d6a113bacf607be2' and sha(pre)=='de7f3c85b8e4420ad71f36e1c4849108a915f6b1dff787110ee6de40c79e0a96'
 pins=json.loads(manifest);held={}
 for x in pins['runtime']+pins['fixtures']:
  p=pathlib.PurePosixPath(x['path']);assert p.parts[0]=='portable_lattice' and not p.is_absolute() and '..' not in p.parts
  f=root/x['path'];assert not f.is_symlink();b=f.read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['blob'];held[x['path']]=b
 assert len(held)==21 and len(pins['runtime'])==18
 src=json.loads(held[VF]);template=json.loads(held[RF]);extra='synthetic-second-wave'
 for side in ('before','after'):
  p=src['panel'][side]
  assert len(p['waves'])==len(p['selected_waves'])==1 and len(p['roster'])==2 and len(p['records'])==2
  p['waves'].append(extra);p['records'].append(dict(id=p['roster'][0],wave=extra,eligible=True,observed=True))
 def adapt(side):
  s=src[side+'_survey'];rs=s['survey_request']['records'];rows=s['analysis_request']['rows'];cols=s['analysis_request']['columns'];pairs=s['ordinal_pairs']
  perm={x['survey']:x['analysis'] for x in pairs};flat={x['analytic_ordinal']:x['flat_row_ordinal'] for x in src[side+'_survey_links']};roster={x['flat_row_ordinal']:x['panel_roster_ordinal'] for x in src[side+'_panel_links']}
  assert set(perm)==set(perm.values())==set(flat)==set(flat.values())==set(roster)==set(roster.values())=={0,1}
  assert all(canon(rows[i])==canon(src['quality'][side]['rows'][flat[i]]) for i in flat)
  assert [r['response_status'] for r in rs]==['complete','partial']
  links=[dict(survey_ordinal=i,roster_ordinal=roster[flat[perm[i]]]) for i in sorted(perm)]
  co=[]
  for i,status in enumerate(('complete','partial')):
   report=copy.deepcopy(s['report']);matrix={k:{a:0 for a in v} for k,v in report['claimed_disposition_matrix'].items()};matrix[status]['all_observed']=1
   report.update(claimed_domain_count=1,claimed_disposition_matrix=matrix,metric_claims=[dict(metric='complete_over_domain',numerator=int(status=='complete'),denominator=1,ratio=str(int(status=='complete')))])
   co.append(dict(survey_ordinals=[i],analysis_ordinals=[perm[i]],report=report))
  p=src['panel'][side];base={k:copy.deepcopy(p[k]) for k in ('roster','waves','records','strata')}
  left={k:copy.deepcopy(p[k]) for k in ('selected_waves','wave_contracts')}
  right=dict(selected_waves=[extra],wave_contracts=[dict(left['wave_contracts'][0],wave=extra)])
  return dict(survey=dict(records=rs,rows=rows,columns=cols,ordinal_pairs=pairs,parent_report=s['report'],cohorts=co),panel=dict(base,left=left,right=right,contract=template['panel']['contract']),links=links)
 env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'}
 keys=('scope','eligibility','disposition','availability')
 def project(c):
  out=collections.Counter()
  for x in c:out[tuple(x[k] for k in keys)]+=x['count']
  return out
 with tempfile.TemporaryDirectory(prefix='lattice-v-r-panel-') as tmp:
  local=pathlib.Path(tmp)
  for x in pins['runtime']:
   f=local/x['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(held[x['path']])
  def call(entry,q):
   assert entry in (V,R);return subprocess.run([sys.executable,'-I','-B',str(local/entry)],cwd=local,env=env,input=canon(q),capture_output=True,timeout=400)
  def actual(entry,q):
   z=call(entry,q);assert z.returncode==0 and not z.stderr,(entry,z.returncode,z.stderr)
   x=json.loads(z.stdout);assert canon(x)+b'\n'==z.stdout;return x,z.stdout
  v,vb=actual(V,src);assert not v['identity_inferred'] and not v['raw_intermediates_emitted']
  results={}
  for side in ('before','after'):
   q=adapt(side);r,rb=actual(R,q);u=r['q_report'];s=v['report']['sides'][side];z=u['linked_summary']
   assert s['delivered']==s['panel_observed']==s['linked_rows']==2 and s['linked_included_complete']['numerator']==1
   assert z['linked_count']==2 and z['jointly_known']==z['joint_all_observed']==1 and z['included_complete']==1
   assert z['included_complete_and_jointly_known']==z['included_complete_and_joint_all_observed']==int(side=='before')
   assert u['unmatched_survey_count']==u['unmatched_panel_count']==0 and project(s['linked_cube'])==project(u['linked_cube'])
   assert u['survey_report_match']['parent_report_matches'] and u['survey_report_match']['all_cohort_reports_match']
   assert all(u[k] is False for k in ('raw_rows_disclosed','identity_inferred','raw_link_ordinals_disclosed','population_inference_verified','selection_performed'))
   common=[]
   for a,b,scope in ((side+'_survey_flow','survey_flow','parent'),(side+'_missingness','missingness','parent'),(side+'_availability','response_availability','parent'),(side+'_disposition','disposition_report','parent'),('panel_'+side,'panel_coverage','left')):
    x=next(x for x in v['stages'] if x['stage']==a);y=next(x for x in r['stage_ledger'] if x['stage']==b and x['scope']==scope)
    assert all(x[k]==y[k] for k in ('input_sha256','stdout_sha256','stdout_bytes')),(side,a)
    common.append(dict(stage=b,**{k:x[k] for k in ('input_sha256','stdout_sha256','stdout_bytes')}))
   results[side]=dict(request_sha256=sha(canon(q)),stdout_sha256=sha(rb),common_stages=common,delivery_count=s['delivered'],linked_complete_count=s['linked_included_complete']['numerator'],linked_summary=z,negative_inference=False,unmatched_survey_count=0,unmatched_panel_count=0)
  bad=adapt('after');bad['links'][1]['roster_ordinal']=bad['links'][0]['roster_ordinal'];z=call(R,bad);assert z.returncode==2 and not z.stdout and z.stderr==b'{"error":"INVALID_RECEIPT_COMPILER"}\n'
  for x in pins['runtime']:assert (local/x['path']).read_bytes()==held[x['path']]
  assert {str(x.relative_to(local)) for x in local.rglob('*') if x.is_file()}=={x['path'] for x in pins['runtime']}
 for n,b in held.items():assert (root/n).read_bytes()==b
 output=dict(schema='lattice.l10.panel-delivery-horizon-alignment.v1',source_pin_manifest_sha256=sha(manifest),preregistration_sha256=sha(pre),V_stdout_sha256=sha(vb),sides=results,negative=dict(case='duplicate explicit roster target',exit=z.returncode,stdout_bytes=0,stderr=z.stderr.decode()),pre_post_source_exact=True,new_functional_credit=0,scope='Actual shared selected-wave and survey receipt alignment. V observes and receives two records at selected wave; R distinguishes one jointly known history. No inferred identity, eligibility, population, or deployment.')
 print(canon(output).decode('ascii'))
if __name__=='__main__':run()
