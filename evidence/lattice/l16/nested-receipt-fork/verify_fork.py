"""Fixed synthetic G receipt fork: coordinate custody vs explicit receiver mapping."""
import copy,hashlib,json,os,pathlib,subprocess,sys,tempfile
G='portable_lattice/l15/multi-collection-co-conformance/joint_collection.py'
C='portable_lattice/l16/multiview-nested-co-conformance/custody_co_conformance.py'
R='portable_lattice/l14/nested-receiver-projection-contract/nested_projection.py'
CF='portable_lattice/l16/multiview-nested-co-conformance/four-views-unterminated.json'
CE='portable_lattice/l16/multiview-nested-co-conformance/four-views-unterminated.expected.json'
RF='portable_lattice/l14/nested-receiver-projection-contract/literal-null-missing.json'
RE='portable_lattice/l14/nested-receiver-projection-contract/literal-null-missing.expected.json'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(q):return json.dumps(q,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def run():
 d=pathlib.Path(__file__).resolve().parent;root=d.parents[3]
 manifest=(d/'SOURCE_PINS.json').read_bytes();pre=(d/'PREREGISTRATION.json').read_bytes()
 assert sha(manifest)=='ab7d8aea2ed8fa92c332129afc831a1933ad507f072c9362411d927bd1bef9ef' and sha(pre)=='73b531667ff672d7b7c29dd07c28b5b48dec69eccf596cd1241620ac260e16e9'
 pins=json.loads(manifest);held={}
 for x in pins['runtime']+pins['fixtures']:
  p=pathlib.PurePosixPath(x['path']);assert p.parts[0]=='portable_lattice' and not p.is_absolute() and '..' not in p.parts
  f=root/x['path'];assert not f.is_symlink();b=f.read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['blob'];held[x['path']]=b
 assert len(held)==33 and len(pins['runtime'])==29
 env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'};ledger=[]
 with tempfile.TemporaryDirectory(prefix='lattice-g-fork-') as tmp:
  local=pathlib.Path(tmp)
  for x in pins['runtime']:
   f=local/x['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(held[x['path']])
  def actual(entry,q,label):
   assert entry in (G,C,R);b=q if isinstance(q,bytes) else canon(q)
   r=subprocess.run([sys.executable,'-I','-B',str(local/entry)],cwd=local,env=env,input=b,capture_output=True,timeout=600);assert r.returncode==0 and not r.stderr,(label,r.returncode,r.stderr)
   x=json.loads(r.stdout);assert canon(x)+b'\n'==r.stdout
   ledger.append({'stage':label,'input_sha256':sha(b),'stdout_sha256':sha(r.stdout)})
   return x,r.stdout
  cq=json.loads(held[CF]);rq=json.loads(held[RF])
  _,gb=actual(G,cq['nested']['request'],'four-document actual G');assert sha(gb)==cq['nested']['stdout_sha256']
  _,ab=actual(G,rq['nested']['request'],'two-document independently actual G');assert sha(ab)==rq['nested']['stdout_sha256'] and sha(ab)!=sha(gb)
  shared={'request':cq['nested']['request'],'stdout_sha256':sha(gb)}
  cq['nested']=shared;cr,cb=actual(C,cq,'original strict custody');assert cb==held[CE]
  rr,rb=actual(R,rq,'original receiver mapping');assert rb==held[RE]
  assert rr['projection_verified_count']==1 and rr['projection_unavailable_count']==1
  q=copy.deepcopy(rq);q['nested']=shared
  dr,db=actual(R,q,'same G receiver projection')
  assert dr['nested_stdout_sha256']==cr['nested_stdout_sha256']==sha(gb)
  assert dr['accepted_documents']==4 and dr['mapped_count']==2 and dr['unmapped_accepted_documents']==2
  assert dr['projection_verified_count']==0 and dr['projection_unavailable_count']==2 and dr['projection_mismatch_count']==0
  assert dr['projection_unavailable_reasons']['missing_or_wrong_path']==2
  assert dr['source_authenticity_verified'] is False and dr['inferred_identity'] is False and not dr['raw_payload_disclosed'] and not cr['missing_bytes_recovered']
  bad=copy.deepcopy(cq);bad['nested']={'request':rq['nested']['request'],'stdout_sha256':sha(ab)}
  z=subprocess.run([sys.executable,'-I','-B',str(local/C)],cwd=local,env=env,input=canon(bad),capture_output=True,timeout=600)
  assert z.returncode==2 and not z.stdout and z.stderr==b'{"error":"INVALID_CUSTODY_CO_CONFORMANCE"}\n'
  for x in pins['runtime']:assert (local/x['path']).read_bytes()==held[x['path']]
  assert {str(x.relative_to(local)) for x in local.rglob('*') if x.is_file()}=={x['path'] for x in pins['runtime']}
 for n,b in held.items():assert (root/n).read_bytes()==b
 result={'schema':'lattice.l16.g-receipt-fork-acceptance.v1','source_pin_manifest_sha256':sha(manifest),'preregistration_sha256':sha(pre),'shared_nested_sha256':sha(gb),'ledger':ledger,'original_receiver':{k:rr[k] for k in ('accepted_documents','mapped_count','projection_verified_count','projection_unavailable_count','projection_mismatch_count')},'shared_g_receiver':{k:dr[k] for k in ('accepted_documents','mapped_count','unmapped_accepted_documents','projection_verified_count','projection_unavailable_count','projection_mismatch_count','projection_unavailable_reasons')},'custody_source_authenticity':False,'negative':{'case':'independently valid different physical-source G receipt substituted into custody','exit':z.returncode,'stdout_bytes':0,'stderr':z.stderr.decode()},'pre_post_source_exact':True,'new_functional_credit':0,'scope':'Actual fixed synthetic G receipt shared by strict coordinate custody and caller-explicit receiver mapping; missing projections are not authenticated identities or recovered bytes.'}
 print(canon(result).decode('ascii'))
if __name__=='__main__':run()
