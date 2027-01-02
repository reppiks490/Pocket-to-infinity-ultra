"""Fixed synthetic two-hop relational trace to selected inert row proof."""
import base64,hashlib,json,os,pathlib,subprocess,sys,tempfile,copy
CHAIN='portable_lattice/l07/typed-chain/typed_chain.py'
TABLE='portable_lattice/l14/inert_table.py'
RANGE='portable_lattice/l14/range-proof/range_proof.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def run():
 d=pathlib.Path(__file__).resolve().parent;root=d.parents[3]
 raw=(d/'synthetic.json').read_bytes();manifest=(d/'SOURCE_PINS.json').read_bytes();pre=(d/'PREREGISTRATION.json').read_bytes()
 assert sha(raw)=='490a4eaa8edab0449b7829161aa88d648cd5091a83ccb1e5d0001cc6cde0f656' and sha(manifest)=='da6b5448e47f14b71fec7badc4caf35d941cc2474097758e2c87129ab4e31a8a' and sha(pre)=='9508776f1cef640243caac29ef08525a51bef8ce0db606baa38967c559659024'
 pins=json.loads(manifest)['runtime'];held={}
 for x in pins:
  p=pathlib.PurePosixPath(x['path']);assert p.parts[0]=='portable_lattice' and not p.is_absolute() and '..' not in p.parts
  f=root/x['path'];assert not f.is_symlink();b=f.read_bytes();assert len(b)==x['bytes'] and sha(b)==x['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==x['blob'];held[x['path']]=b
 assert len(held)==4
 exp=json.loads(pre)['expected'];ledger=[];env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'}
 with tempfile.TemporaryDirectory(prefix='lattice-four-runtime-') as tmp:
  p=pathlib.Path(tmp)
  for n,b in held.items():
   f=p/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
  def call(entry,q):
   assert entry in (CHAIN,TABLE,RANGE);return subprocess.run([sys.executable,'-I','-B',str(p/entry)],cwd=p,env=env,input=q,capture_output=True,timeout=30)
  def actual(entry,q,stage):
   q=q if isinstance(q,bytes) else canon(q);z=call(entry,q);assert z.returncode==0 and not z.stderr,(stage,z.returncode,z.stderr)
   x=json.loads(z.stdout);assert canon(x)+b'\n'==z.stdout
   ledger.append(dict(stage=stage,input_sha256=sha(q),stdout_sha256=sha(z.stdout),stdout_bytes=len(z.stdout)));return x
  tr=actual(CHAIN,raw,'actual typed relational chain')
  assert tr['counts']['terminal_resolved']==exp['all_resolved'] and tr['counts']['terminal_unresolved']==exp['all_unresolved']
  assert [x['terminal_status'] for x in tr['child_traces']]==exp['all_terminal_states']
  fields=['child_index','bridge_status','terminal_status','terminal_parent_index']
  rows=[[x[k] for k in fields] for x in tr['child_traces']]
  assert [x[0] for x in rows]==list(range(9))
  # Explicit fixed ordinal projection: null stays null and unresolved is not joined.
  table=dict(headers=fields,rows=rows)
  bundle=actual(TABLE,dict(operation='encode',table=table),'actual inert table encode')
  restored=actual(TABLE,dict(operation='decode',**bundle),'actual inert table decode')
  assert canon(restored)==canon(table)
  start,end=exp['selected_ordinal_range'];assert [x[2] for x in rows[start:end]]==exp['selected_statuses'] and [x[3] for x in rows[start:end]]==exp['selected_parent_indices']
  cm=actual(RANGE,dict(operation='commit',bundle=bundle),'actual table commitment')
  proof=actual(RANGE,dict(operation='prove',bundle=bundle,start=start,end=end),'actual selected range proof')
  assert cm['root_sha256']==proof['root_sha256'] and cm['row_count']==9 and cm['columns']==4
  lines=[x.split(',') for x in bundle['transport'][:-1].split('\n')];assert len(lines)==10
  q=dict(operation='verify',proof=proof,expected_root=cm['root_sha256'],header_tokens=lines[0],selected_rows=lines[1+start:1+end])
  ver=actual(RANGE,q,'actual selective range verify');assert ver['verified'] is True and ver['membership_rows']==exp['verified_rows'] and ver['start']==start and ver['end']==end
  bad=copy.deepcopy(q);assert bad['selected_rows'][0][3]=='L14_'+base64.urlsafe_b64encode(b'null').decode().rstrip('=');bad['selected_rows'][0][3]='L14_'+base64.urlsafe_b64encode(b'0').decode().rstrip('=')
  z=call(RANGE,canon(bad));assert z.returncode==2 and not z.stdout and z.stderr==b'{"error":{"code":"INVALID_INPUT"}}\n'
  assert {str(x.relative_to(p)) for x in p.rglob('*') if x.is_file()}==set(held)
  for n,b in held.items():assert (p/n).read_bytes()==b
 for n,b in held.items():assert (root/n).read_bytes()==b
 result=dict(schema='lattice.l20.four-file-relational-range.v1',runtime_files=4,source_pin_manifest_sha256=sha(manifest),preregistration_sha256=sha(pre),direct_receipts=ledger,counts=dict(resolved=tr['counts']['terminal_resolved'],unresolved=tr['counts']['terminal_unresolved'],table_rows=9,selected_membership_count=3,selected_resolved=1,selected_unresolved=2),selected_ordinal_range=[start,end],root_sha256=cm['root_sha256'],negative=dict(case='replace selected ambiguous null parent token with zero at pinned root',input_sha256=sha(canon(bad)),exit=z.returncode,stdout_bytes=0,stderr=z.stderr.decode()),pre_post_source_exact=True,new_functional_credit=0,scope='Fixed synthetic ordinal diagnostic trace→inert typed table→selected proof. Raw rows never emitted, no actual identity, source authenticity, arbitrary dispatch, host or deployment.')
 print(canon(result).decode('ascii'))
if __name__=='__main__':run()
