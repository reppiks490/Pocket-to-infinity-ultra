"""Fixed supplied chunk receipt to declared graph metadata comparison."""
from pathlib import Path
import base64,hashlib,json,os,subprocess,sys,copy
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
PINS=json.loads((HERE/'SOURCE_PINS.json').read_text())
PRE=json.loads((HERE/'PREREGISTRATION.json').read_text())['expected']
Q=json.loads((HERE/'synthetic.json').read_text())
L16='portable_lattice/l16/chunk-stream/stream_quarantine.py';L17='portable_lattice/l17/graph-delta/graph_delta.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def cj(q):return json.dumps(q,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()
def check():
 assert len(PINS)==4 and {x['path'] for x in PINS}=={L16,L17,'portable_lattice/l16/quarantine.py','portable_lattice/l17/provenance_dag.py'}
 for p in PINS:
  f=ROOT/p['path'];assert f.is_file() and not f.is_symlink()
  b=f.read_bytes();assert len(b)==p['bytes'] and sha(b)==p['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==p['blob']
def request(raw,parts):
 off=0;chunks=[]
 for n in parts:
  b=raw[off:off+n];assert len(b)==n
  chunks.append({'offset':off,'length':n,'sha256':sha(b),'base64':base64.b64encode(b).decode()});off+=n
 assert off==len(raw)
 return {'total_bytes':len(raw),'source_sha256':sha(raw),'chunks':chunks}
def main():
 check();ledger=[]
 def call(path,q,label,expected=0):
  assert path in (L16,L17)
  args=['-B','-s','-m','portable_lattice.l16.chunk-stream.stream_quarantine'] if path==L16 else ['-I','-B',str(ROOT/L17)]
  raw=cj(q);p=subprocess.run([sys.executable,*args],input=raw,capture_output=True,cwd=ROOT,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=10)
  assert p.returncode==expected
  ledger.append({'stage':label,'entrypoint':path,'input_sha256':sha(raw),'stdout_sha256':sha(p.stdout),'stderr_sha256':sha(p.stderr),'stdout_bytes':len(p.stdout),'exit':p.returncode})
  if expected:
   assert not p.stdout
   return None
  assert not p.stderr and cj(json.loads(p.stdout))+b'\n'==p.stdout
  return json.loads(p.stdout)
 a=bytes.fromhex(Q['a_hex']);b=bytes.fromhex(Q['b_hex'])
 cases={'whole':(a,[len(a)]),'byte_seams':(a,[1]*len(a)),'alternate':(b,[1]*len(b))}
 actuals={};graphs={};digests={}
 for name,(raw,parts) in cases.items():
  q=request(raw,parts);actual=call(L16,q,name+': actual stream')
  # Independent exact physical-line geometry and byte hash.
  chunks=raw.split(b'\n');lines=[p+b'\n' for p in chunks[:-1]]+([chunks[-1]] if chunks[-1] else [])
  offset=0;expect=[]
  for n,p in enumerate(lines,1):
   row={'line':n,'offset':offset,'length':len(p),'sha256':sha(p),'status':'rejected' if p==b'\n' else 'accepted'}
   if p==b'\n':row['reason']='blank_line'
   else:assert isinstance(json.loads(p),dict)
   expect.append(row);offset+=len(p)
  assert offset==len(raw) and actual['line_receipts']==expect and actual['source_sha256']==sha(raw)
  assert actual['counts']=={'lines':3,'accepted':2,'rejected':1}
  manifest=[{k:x[k] for k in ('offset','length','sha256')} for x in q['chunks']]
  h={'source-bytes':sha(raw),'chunk-manifest':sha(cj(manifest)),'stream-receipt':ledger[-1]['stdout_sha256']}
  digests[name]=h;actuals[name]=actual
  graphs[name]={'datasets':[{'dataset_id':k,'kind':'generated' if k=='stream-receipt' else 'external','sha256':v} for k,v in h.items()],
                'steps':[{'step_id':'audit-supplied-chunks','inputs':['source-bytes','chunk-manifest'],'outputs':['stream-receipt']}]}
 assert actuals['whole']==actuals['byte_seams']
 assert digests['whole']['stream-receipt']==digests['byte_seams']['stream-receipt']
 geometry=lambda q:[{k:v for k,v in r.items() if k!='sha256'} for r in q['line_receipts']]
 assert geometry(actuals['byte_seams'])==geometry(actuals['alternate'])
 results={}
 for label,left,right in [('whole_to_byte_seams','whole','byte_seams'),('byte_seams_to_alternate','byte_seams','alternate')]:
  q={'before':graphs[left],'after':graphs[right],'targets':[{'type':'dataset','id':'stream-receipt'}]}
  d=call(L17,q,label+': actual declared graph delta')
  changed=[x['dataset_id'] for x in d['dataset_changes']]
  assert d['graphs_valid'] and changed==PRE[label]['changed_dataset_ids']
  assert all(x['digest_changed'] and not x['kind_changed'] and not x['producer_changed'] for x in d['dataset_changes'])
  assert d['nodes']['added']==d['nodes']['removed']==d['edges']['added']==d['edges']['removed']==d['step_changes']==[]
  t=d['targets'][0];assert t['ancestors_added']==t['ancestors_removed']==t['common_ancestor_path_changes']==[] and t['before']==t['after']
  assert d['before_claims_sha256']!=d['after_claims_sha256']
  results[label]={'changed_dataset_ids':changed,'ancestry_equal':True,'edge_sets_equal':True,'source_same':digests[left]['source-bytes']==digests[right]['source-bytes'],'receipt_same':digests[left]['stream-receipt']==digests[right]['stream-receipt'],'graph_result_sha256':ledger[-1]['stdout_sha256']}
 bad=copy.deepcopy(q);bad['after']['steps'][0]['inputs'][1]='undeclared-manifest'
 call(L17,bad,'undeclared graph input refusal',2)
 check()
 print(cj({'scope':'Fixed synthetic source bytes, measured chunk-manifest digests, actual stream outputs and explicitly declared graph; no execution inference, authenticity, recovery or source truth.',
            'actual_stage_receipts':ledger,'measured_digests':digests,'actual_graph_comparisons':results,'same_geometry_status_alternate':True,'runtime_verified_pre_post':True,'new_product_method_or_fixture_credit':0}).decode())
if __name__=='__main__':main()
