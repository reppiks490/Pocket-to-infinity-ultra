"""Fixed synthetic P receipt fork into actual L12-Q and L10-Q consumers."""
import copy,hashlib,json,os,pathlib,subprocess,sys,tempfile
P='portable_lattice/l12/shared-horizon-reporting-contract/horizon_contract.py'
D='portable_lattice/l12/shared-horizon-delivery-evidence/horizon_delivery.py'
Q='portable_lattice/l10/partition-horizon-denominator-bridge/denominator_bridge.py'
F='portable_lattice/l12/shared-horizon-delivery-evidence/unknown-history-delivered.json'
E='portable_lattice/l12/shared-horizon-delivery-evidence/unknown-history-delivered.expected.json'
ALT='portable_lattice/l12/shared-horizon-delivery-evidence/empty.json'
QF='portable_lattice/l10/partition-horizon-denominator-bridge/zero-links.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def run():
 d=pathlib.Path(__file__).resolve().parent;root=d.parents[3]
 manifest=(d/'SOURCE_PINS.json').read_bytes();pre=(d/'PREREGISTRATION.json').read_bytes()
 assert sha(manifest)=='d7b884d21da8a811e1f6c4eb4190d4085e92bf23625e56005fa009a851556002' and sha(pre)=='b28d445ff21e375effe70521479bcd48b2012564a8113e96e5bf11e5b2ca0c12'
 pins=json.loads(manifest);held={}
 for x in pins['runtime']+pins['fixtures']:
  p=pathlib.PurePosixPath(x['path']);assert p.parts[0]=='portable_lattice' and not p.is_absolute() and '..' not in p.parts
  f=root/x['path'];assert not f.is_symlink();b=f.read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['blob'];held[x['path']]=b
 assert len(held)==20 and len(pins['runtime'])==16
 env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'};ledger=[]
 with tempfile.TemporaryDirectory(prefix='lattice-horizon-fork-') as tmp:
  local=pathlib.Path(tmp)
  for x in pins['runtime']:
   f=local/x['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(held[x['path']])
  def actual(entry,q,label):
   assert entry in (P,D,Q);b=q if isinstance(q,bytes) else canon(q)
   r=subprocess.run([sys.executable,'-I','-B',str(local/entry)],cwd=local,env=env,input=b,capture_output=True,timeout=400);assert r.returncode==0 and not r.stderr,(label,r.returncode,r.stderr)
   x=json.loads(r.stdout);assert canon(x)+b'\n'==r.stdout
   ledger.append({'stage':label,'input_sha256':sha(b),'stdout_sha256':sha(r.stdout)})
   return x,r.stdout
  dq=json.loads(held[F]);h=dq['horizons'];p,pb=actual(P,h['request'],'shared horizon original P');assert sha(pb)==h['stdout_sha256']
  # Identity of the receipt, not identity of survey/panel persons.
  fresh={'request':h['request'],'stdout_sha256':sha(pb)};assert fresh==h
  dq['horizons']=fresh;dr,db=actual(D,dq,'L12 delivery consumer');assert db==held[E]
  q=json.loads(held[QF]);assert q['links']==[];q['panel']=fresh;qr,qb=actual(Q,q,'L10 denominator consumer')
  assert dr['horizons_stdout_sha256']==qr['panel_stdout_sha256']==sha(pb)
  assert dr['original_horizon_disposition']==qr['panel_contract_disposition']==p['overall_disposition']=='met'
  assert len(p['strata'])==len(dr['strata'])==len(qr['panel_margins'])==1
  ps=p['strata'][0];ds=dr['strata'][0];ms=qr['panel_margins'][0]
  assert ps['joint_known_count']==ms['joint_known_count']==1 and ps['joint_all_observed_count']==ms['joint_all_observed_count']==1
  assert ds['history_counts']=={'all_observed':1,'complete_known_not_all_observed':0,'unknown_in_history':1}
  assert ms['roster_count']==2 and sum(ds['history_counts'].values())==2
  assert ds['history_delivery_matrix']['all_observed']['observed_unreceived']==1 and ds['history_delivery_matrix']['unknown_in_history']['observed_delivered_conforming']==1
  assert qr['linked_summary']['linked_count']==0 and qr['unmatched_panel_count']==2 and qr['unmatched_survey_count']==2
  assert not dr['identity_inferred'] and not dr['unreceived_quality_inferred'] and not qr['identity_inferred'] and not qr['population_inference_verified']
  alt=json.loads(held[ALT])['horizons'];ar,ab=actual(P,alt['request'],'independently valid empty horizon P');assert sha(ab)==alt['stdout_sha256'] and sha(ab)!=sha(pb)
  bad=copy.deepcopy(dq);bad['horizons']={'request':alt['request'],'stdout_sha256':sha(ab)}
  z=subprocess.run([sys.executable,'-I','-B',str(local/D)],cwd=local,env=env,input=canon(bad),capture_output=True,timeout=400)
  assert z.returncode==2 and not z.stdout and z.stderr==b'{"error":"INVALID_SHARED_HORIZON_DELIVERY"}\n'
  for x in pins['runtime']:assert (local/x['path']).read_bytes()==held[x['path']]
  assert {str(x.relative_to(local)) for x in local.rglob('*') if x.is_file()}=={x['path'] for x in pins['runtime']}
 for n,b in held.items():assert (root/n).read_bytes()==b
 result={'schema':'lattice.l12.horizon-receipt-fork-acceptance.v1','source_pin_manifest_sha256':sha(manifest),'preregistration_sha256':sha(pre),'shared_horizon_sha256':sha(pb),'ledger':ledger,'delivery_history_counts':ds['history_counts'],'delivery_matrix':ds['history_delivery_matrix'],'joint_known_count':1,'joint_all_observed_count':1,'panel_roster_count':2,'unmatched_survey_count':2,'unmatched_panel_count':2,'linked_count':0,'negative':{'case':'independently valid empty horizon substituted into nonempty delivery','exit':z.returncode,'stdout_bytes':0,'stderr':z.stderr.decode()},'pre_post_source_exact':True,'new_functional_credit':0,'scope':'Actual P receipt shared by two fixed synthetic consumers; panel history, selected delivery, and unrelated explicitly unlinked survey remain separate. No raw records, source authenticity, actual links, or deployment.'}
 print(canon(result).decode('ascii'))
if __name__=='__main__':run()
