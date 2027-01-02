"""Exact synthetic horizon support via fixed known/observed projections."""
import hashlib,json,os,pathlib,subprocess,sys,tempfile,copy
N='portable_lattice/l12/stratified-panel-coverage-contract/coverage_contract.py'
P='portable_lattice/l12/shared-horizon-reporting-contract/horizon_contract.py'
F='portable_lattice/l06/observed-frontier/observed_frontier.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def run():
 d=pathlib.Path(__file__).resolve().parent;root=d.parents[3]
 raw=(d/'synthetic.json').read_bytes();manifest=(d/'SOURCE_PINS.json').read_bytes();pre=(d/'PREREGISTRATION.json').read_bytes()
 assert sha(raw)=='e2375a8294c4c9074697fc44047edb10d6c089ab5bf7b847198a5d4adb46f15f' and sha(manifest)=='d4a897f0ff62179cc8bb2989a0d0c674a296b995c945195a79208d3669a61639' and sha(pre)=='50445a20029a25127f036ca7179da06c278e14ec8936a1a23dcfa60bd8b901ef'
 pins=json.loads(manifest)['runtime'];held={}
 for x in pins:
  p=pathlib.PurePosixPath(x['path']);assert p.parts[0]=='portable_lattice' and not p.is_absolute() and '..' not in p.parts
  f=root/x['path'];assert not f.is_symlink();b=f.read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x.get('blob',x.get('git_blob'));held[x['path']]=b
 assert len(held)==6
 src=json.loads(raw);exp=json.loads(pre)['expected'];ledger=[];env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'}
 def rat(a,b):return dict(numerator=a,denominator=b)
 with tempfile.TemporaryDirectory(prefix='lattice-horizon-frontier-') as tmp:
  p=pathlib.Path(tmp)
  for n,b in held.items():
   f=p/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
  def actual(entry,q,stage):
   assert entry in (N,P,F);raw=canon(q);z=subprocess.run([sys.executable,'-I','-B',str(p/entry)],cwd=p,env=env,input=raw,capture_output=True,timeout=60);assert z.returncode==0 and not z.stderr,(stage,z.returncode,z.stderr)
   x=json.loads(z.stdout);assert canon(x)+b'\n'==z.stdout;ledger.append(dict(stage=stage,input_sha256=sha(raw),stdout_sha256=sha(z.stdout),stdout_bytes=len(z.stdout)));return x,sha(z.stdout)
  base={k:src[k] for k in ('roster','waves','records','strata')};legs={}
  for side in ('left','right'):
   q=dict(base,selected_waves=src[side],wave_contracts=[dict(wave=w,min_known_eligible_rows=1,min_observed_of_known_eligible=rat(0,1),min_reported_of_roster=rat(0,1)) for w in src[side]])
   _,h=actual(N,q,side+' actual coverage');legs[side]=dict(request=q,stdout_sha256=h)
  pval,ph=actual(P,dict(**legs,contract=dict(min_joint_known_count=1,min_joint_known_of_roster=rat(0,1),min_joint_all_observed_of_joint_known=rat(0,1))),'actual shared horizon')
  s=pval['strata'][0];assert s['roster_count']==4
  oracle={k:s[name] for k,name in {'left_known':'left_known_count','right_known':'right_known_count','joint_known':'joint_known_count','left_observed':'left_all_observed_count','right_observed':'right_all_observed_count','joint_observed':'joint_all_observed_count'}.items()}
  assert all(oracle[k]==exp[k] for k in oracle)
  rd={(x['id'],x['wave']):x for x in src['records']};rows=[]
  # Explicit supplied record-state projection; false known observation is
  # retained, explicitly unobserved is null only in the observation projection.
  for pid in src['roster']:
   row={}
   for i,w in enumerate(src['waves']):
    z=rd.get((pid,w))
    if z is not None:
     row['known_'+str(i)]=z['observed']
     row['observed_'+str(i)]=True if z['observed'] else None
   rows.append(row)
  indices={'left':[0,1],'right':[1,2],'joint':[0,1,2]};results={}
  for scope,idx in indices.items():
   for policy in ('known','observed'):
    fields=[policy+'_'+str(i) for i in idx]
    q=dict(required_columns=fields,candidates=[],strata=[dict(stratum_id='synthetic-roster',minimum_complete=0,rows=rows)])
    direct=sum(all(k in r and r[k] is not None for k in fields) for r in rows)
    r,rh=actual(F,q,scope+' '+policy+' frontier')
    assert r['required_complete_support']==[direct] and direct==oracle[scope+'_'+policy] and r['evaluated_subset_count']==r['feasible_subset_count']==1 and not r['actual_selection_performed']
    results[scope+'_'+policy]=direct
  bad=copy.deepcopy(rows)
  for row in bad:
   for k in list(row):
    if k.startswith('known_') and row[k] is False:del row[k]
  q=dict(required_columns=['known_0','known_1','known_2'],candidates=[],strata=[dict(stratum_id='synthetic-roster',minimum_complete=0,rows=bad)])
  r,rh=actual(F,q,'mistaken drop known false contrast')
  assert r['required_complete_support']==[exp['mistaken_known_joint']] and exp['mistaken_known_joint']!=oracle['joint_known']
  assert {str(x.relative_to(p)) for x in p.rglob('*') if x.is_file()}==set(held)
  for n,b in held.items():assert (p/n).read_bytes()==b
 for n,b in held.items():assert (root/n).read_bytes()==b
 out=dict(schema='lattice.l12.horizon-complete-case-bridge.v1',runtime_files=6,source_pin_manifest_sha256=sha(manifest),preregistration_sha256=sha(pre),direct_receipts=ledger,horizon_stdout_sha256=ph,actual_panel_counts=oracle,exact_frontier_counts=results,mistaken_known_joint=exp['mistaken_known_joint'],pre_post_source_exact=True,new_functional_credit=0,scope='Known includes explicit false/ineligible and missing observation; unknown remains absent. Actual shared-horizon counts exactly correspond to explicit complete-case projections; dropped-false contrast changes known support, not actual records. No raw output, identity, imputation, automatic selection, host or deployment.')
 print(canon(out).decode('ascii'))
if __name__=='__main__':run()
