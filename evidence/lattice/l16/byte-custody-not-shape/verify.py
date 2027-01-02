"""Fixed scalar JSONL custody to typed shape comparison, no arbitrary dispatch."""
from pathlib import Path
import base64,hashlib,json,os,subprocess,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
PINS=json.loads((HERE/'SOURCE_PINS.json').read_text())
PRE=json.loads((HERE/'PREREGISTRATION.json').read_text())['expected']
Q=json.loads((HERE/'synthetic.json').read_text())
L16='portable_lattice/l16/chunk-stream/stream_quarantine.py';L15='portable_lattice/l15/nested_shape.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def cj(q):return json.dumps(q,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(',',':')).encode()
def check():
 assert len(PINS)==3 and {p['path'] for p in PINS}=={L16,L15,'portable_lattice/l16/quarantine.py'}
 for p in PINS:
  f=ROOT/p['path'];assert f.is_file() and not f.is_symlink()
  b=f.read_bytes();assert len(b)==p['bytes'] and sha(b)==p['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+bytes([0])+b).hexdigest()==p['blob']
def request(raw):
 return {'total_bytes':len(raw),'source_sha256':sha(raw),'chunks':[{'offset':i,'length':1,'sha256':sha(raw[i:i+1]),'base64':base64.b64encode(raw[i:i+1]).decode()} for i in range(len(raw))]}
def strict_pairs(pairs):
 out={}
 for k,v in pairs:
  if k in out:raise ValueError('duplicate_key')
  out[k]=v
 return out
def main():
 check();ledger=[]
 def call(path,q,label,expected=0):
  assert path in (L16,L15)
  args=['-B','-s','-m','portable_lattice.l16.chunk-stream.stream_quarantine'] if path==L16 else ['-I','-B',str(ROOT/L15)]
  raw=cj(q);p=subprocess.run([sys.executable,*args],input=raw,capture_output=True,cwd=ROOT,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=10)
  assert p.returncode==expected,(label,p.returncode,p.stderr)
  ledger.append({'stage':label,'entrypoint':path,'input_sha256':sha(raw),'stdout_sha256':sha(p.stdout),'stderr_sha256':sha(p.stderr),'stdout_bytes':len(p.stdout),'exit':p.returncode})
  assert not p.stderr
  return json.loads(p.stdout)
 docs={};receipts={};raws={};counts={}
 for name in ('original','reserialized','duplicate_key'):
  raw=bytes.fromhex(Q[name+'_hex']);raws[name]=raw
  a=call(L16,request(raw),name+': actual byte custody')
  assert a['source_sha256']==sha(raw) and a['total_bytes']==len(raw)
  lines=raw.splitlines(keepends=True);expected=[];parsed=[];off=0
  for n,line in enumerate(lines,1):
   item={'line':n,'offset':off,'length':len(line),'sha256':sha(line)}
   try:q=json.loads(line,object_pairs_hook=strict_pairs)
   except ValueError as ex:
    assert str(ex)=='duplicate_key';item.update(status='rejected',reason='duplicate_key')
   else:
    assert type(q) is dict and all(type(v) in (str,int,float,bool,type(None)) for v in q.values())
    item['status']='accepted';parsed.append(q)
   expected.append(item);off+=len(line)
  assert a['line_receipts']==expected and off==len(raw)
  assert a['counts']=={'lines':len(lines),'accepted':len(parsed),'rejected':len(lines)-len(parsed)}
  assert len(parsed)==PRE[name+'_accepted']
  docs[name]=parsed;receipts[name]=a;counts[name]=a['counts']
 assert cj(docs['original'])==cj(docs['reserialized'])
 assert receipts['original']['source_sha256']!=receipts['reserialized']['source_sha256']
 assert all(a['sha256']!=b['sha256'] for a,b in zip(receipts['original']['line_receipts'],receipts['reserialized']['line_receipts']))
 assert counts['duplicate_key']['rejected']==1
 # Full coverage gate: no consumer call for rejected-line source.
 shape={}
 for name in ('original','reserialized'):
  assert counts[name]['rejected']==0
  q={'mode':'documents','before':docs[name],'after':docs[name]}
  a=call(L15,q,name+': actual admitted shape')
  assert a['documents_after']==a['documents_before']==2 and a['comparison_available']
  assert all(r['before']==r['after'] for r in a['paths'])
  shape[name]=ledger[-1]['stdout_sha256']
 assert shape['original']==shape['reserialized']
 bad=request(raws['reserialized']);bad['source_sha256']=sha(raws['original'])
 err=call(L16,bad,'alternate bytes under old source pin',2);assert err=={'error':'source_sha256_mismatch'}
 check()
 print(cj({'scope':'Fixed synthetic scalar JSONL only. Actual byte custody and actual admitted shape; no recovery, authenticity, full nested JSONL acceptance or source truth.','actual_stage_receipts':ledger,'counts':counts,'source_digests':{k:v['source_sha256'] for k,v in receipts.items()},'admitted_shape_digests':shape,'duplicate_key_full_shape':'withheld (one of two lines rejected)','same_shape_receipt':True,'different_source_and_line_digests':True,'pre_post_source_exact':True,'new_product_method_or_fixture_credit':0}).decode())
if __name__=='__main__':main()
