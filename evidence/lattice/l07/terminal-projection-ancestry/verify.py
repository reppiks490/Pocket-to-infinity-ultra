"""Fixed actual typed relational receipt and declared ancestry change."""
import copy,hashlib,json,os,pathlib,subprocess,sys,tempfile
CHAIN='portable_lattice/l07/typed-chain/typed_chain.py'
DELTA='portable_lattice/l17/graph-delta/graph_delta.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def run():
 d=pathlib.Path(__file__).resolve().parent;root=d.parents[3];raw=(d/'synthetic.json').read_bytes();manifest=(d/'SOURCE_PINS.json').read_bytes();pre=(d/'PREREGISTRATION.json').read_bytes()
 assert sha(raw)=='490a4eaa8edab0449b7829161aa88d648cd5091a83ccb1e5d0001cc6cde0f656' and sha(manifest)=='57fcedd80ecc79fd4febcd952fba59ae43f2adf384edd487ec98556b89304c35' and sha(pre)=='b9dbed9e735f7324f12262b591f54bfcf9f15a8ea4fadde4ad60e7559870243f'
 pins=json.loads(manifest)['runtime'];held={}
 for x in pins:
  p=pathlib.PurePosixPath(x['path']);assert p.parts[0]=='portable_lattice' and not p.is_absolute() and '..' not in p.parts
  f=root/x['path'];assert not f.is_symlink();b=f.read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['blob'];held[x['path']]=b
 assert len(held)==4
 src=json.loads(raw);after=copy.deepcopy(src);after['bridges']=list(reversed(after['bridges']));assert canon(src)!=canon(after)
 env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'};ledger=[];expected=json.loads(pre)['expected']
 with tempfile.TemporaryDirectory(prefix='lattice-terminal-ancestry-') as tmp:
  p=pathlib.Path(tmp)
  for n,b in held.items():
   f=p/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
  def call(entry,q):
   assert entry in (CHAIN,DELTA);return subprocess.run([sys.executable,'-I','-B',str(p/entry)],cwd=p,env=env,input=canon(q),capture_output=True,timeout=30)
  def actual(entry,q,stage):
   z=call(entry,q);assert z.returncode==0 and not z.stderr,(stage,z.returncode,z.stderr)
   v=json.loads(z.stdout);assert canon(v)+b'\n'==z.stdout;ledger.append(dict(stage=stage,input_sha256=sha(canon(q)),stdout_sha256=sha(z.stdout),stdout_bytes=len(z.stdout)));return v,sha(z.stdout)
  graphs={};projections={};receipts={}
  for side,q in (('before',src),('after',after)):
   tr,h=actual(CHAIN,q,side+' actual typed chain')
   assert tr['counts']['terminal_resolved']==expected['resolved'] and tr['counts']['terminal_unresolved']==expected['unresolved']
   # fixed ordinal projection, deliberately omits bridge position; never hidden as same full receipt.
   projection=[[x['child_index'],x['terminal_status'],x['terminal_parent_index']] for x in tr['child_traces']]
   assert [x[0] for x in projection]==list(range(9))
   ph=sha(canon(projection));projections[side]=ph;receipts[side]=h
   datasets=[]
   for ident,value in [('children',q['children']),('bridge-'+side,q['bridges']),('parents',q['parents']),('key-spec',{k:q[k] for k in ('child_keys','bridge_keys','bridge_parent_keys','parent_keys')})]:
    datasets.append(dict(dataset_id=ident,kind='external',sha256=sha(canon(value))))
   datasets.extend([dict(dataset_id='chain-receipt',kind='generated',sha256=h),dict(dataset_id='terminal-projection',kind='generated',sha256=ph)])
   graphs[side]=dict(datasets=datasets,steps=[dict(step_id='assemble-and-chain',inputs=['children','bridge-'+side,'parents','key-spec'],outputs=['chain-receipt']),dict(step_id='project-terminal',inputs=['chain-receipt'],outputs=['terminal-projection'])])
  assert projections['before']==projections['after'] and receipts['before']!=receipts['after']
  q=dict(before=graphs['before'],after=graphs['after'],targets=[dict(type='dataset',id='terminal-projection')])
  out,h=actual(DELTA,q,'actual declared graph delta')
  assert out['graphs_valid'] is True
  ch=out['dataset_changes'];assert len(ch)==1 and ch[0]['dataset_id']=='chain-receipt' and ch[0]['digest_changed'] is True
  assert len(out['step_changes'])==1 and out['step_changes'][0]['step_id']=='assemble-and-chain' and out['step_changes'][0]['inputs_changed'] is True
  target=out['targets'][0]
  assert target['target']==dict(type='dataset',id='terminal-projection') and target['ancestors_added']==[dict(type='dataset',id='bridge-after')] and target['ancestors_removed']==[dict(type='dataset',id='bridge-before')]
  assert len(out['edges']['added'])==len(out['edges']['removed'])==1
  bad=copy.deepcopy(q);bad['after']['steps'][0]['inputs'][1]='undeclared-bridge'
  z=call(DELTA,bad);assert z.returncode==2 and not z.stdout and z.stderr==b'{"error":"INVALID_GRAPH"}\n'
  assert {str(x.relative_to(p)) for x in p.rglob('*') if x.is_file()}==set(held)
  for n,b in held.items():assert (p/n).read_bytes()==b
 for n,b in held.items():assert (root/n).read_bytes()==b
 out=dict(schema='lattice.l07.terminal-projection-ancestry.v1',source_pin_manifest_sha256=sha(manifest),preregistration_sha256=sha(pre),direct_receipts=ledger,runtime_files=4,terminal_projection_sha256=projections['before'],full_receipt_sha256=receipts,terminal_projection_same=True,full_receipt_differs=True,resolved=3,unresolved=6,graph_delta_sha256=h,declared_ancestors_added=target['ancestors_added'],declared_ancestors_removed=target['ancestors_removed'],negative=dict(case='undeclared graph input',exit=z.returncode,stdout_bytes=0,stderr=z.stderr.decode()),pre_post_source_exact=True,new_functional_credit=0,scope='Actual fixed synthetic typed-chain receipt before/after and explicit declared lineage from measured bytes. Terminal projection equality is not full receipt equality or external source authenticity. No raw rows output, automatic execution/scheduling, host or deployment.')
 print(canon(out).decode('ascii'))
if __name__=='__main__':run()
