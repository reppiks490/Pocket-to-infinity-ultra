"""Fixed synthetic evidence, not an application interface."""
import hashlib,json,subprocess,sys,copy
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parent
PINS=json.loads((ROOT/'SOURCE_PINS.json').read_text())
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()
for s in PINS:
 p=ROOT/s['path'];assert p.is_file() and not p.is_symlink()
 b=p.read_bytes();assert len(b)==s['size'] and sha(b)==s['sha256']
calls=[]
def call(stage,q,expected=0):
 if stage=='chunk':args=[sys.executable,'-B','-s','-m','portable_lattice.l14.chunks.chunk_transport']
 elif stage=='codec':args=[sys.executable,'-I','-B',str(ROOT/'portable_lattice/l14/inert_table.py')]
 else:
  assert stage=='fk';args=[sys.executable,'-I','-B',str(ROOT/'portable_lattice/l07/foreign_key_audit.py')]
 wire=canon(q);r=subprocess.run(args,cwd=ROOT,input=wire,env={'PATH':'/usr/bin:/bin','PYTHONHASHSEED':'0','LC_ALL':'C.UTF-8','TZ':'UTC'},capture_output=True,timeout=30)
 assert r.returncode==expected,(stage,r.returncode,r.stderr)
 assert (bool(r.stdout),bool(r.stderr))==((True,False) if expected==0 else (False,True))
 calls.append(dict(stage=stage,request_sha256=sha(wire),exit=expected,stdout_sha256=sha(r.stdout),stderr_sha256=sha(r.stderr)))
 return json.loads(r.stdout) if expected==0 else None
def oracle(rows):
 # For this bounded supplied scalar fixture only, JSON spelling is an
 # independent exact type discriminator (int, bool, binary64 zero, null).
 keys=[canon(r[0]) for r in rows];children=[canon(r[1]) for r in rows]
 groups={}
 for i,k in enumerate(keys):groups.setdefault(k,[]).append(i)
 parents=['unique' if len(groups[k])==1 else 'duplicate' for k in keys]
 child=['orphan' if k not in groups else 'valid' if len(groups[k])==1 else 'ambiguous' for k in children]
 return parents,child,[v for v in groups.values() if len(v)>1]
def fk(rows):
 report=call('fk',dict(parents=[{'id':r[0]} for r in rows],children=[{'ref':r[1]} for r in rows],parent_keys=['id'],child_keys=['ref']))
 ap,ac,ag=oracle(rows)
 assert ap==[x['status'] for x in report['parents']]
 assert ac==[x['status'] for x in report['children']]
 assert ag==[x['parent_indices'] for x in report['duplicate_parent_groups']]
 for group,expected in [('parents',ap),('children',ac)]:
  counts=report['counts'][group];assert counts['input']==len(expected)
  assert all(counts[s]==n for s,n in Counter(expected).items())
 return dict(counts=report['counts'],parent_status=ap,child_status=ac,duplicate_parent_indices=ag,receipt_sha256=sha(canon(report)+b'\n'))
def model(third):
 rows=[[0,0],[False,False],[third,third],[1,1]]
 table={'headers':['parent_key','child_key'],'rows':rows}
 bundle=call('chunk',dict(operation='split',table=table,max_chunk_rows=2))
 assert [c['index'] for c in bundle['chunks']]==[0,1]
 local=[]
 for c in bundle['chunks']:
  part=call('codec',dict(operation='decode',transport=c['transport'],manifest=c['manifest']))
  assert canon(part)==canon(dict(headers=table['headers'],rows=rows[c['offset']:c['offset']+c['count']]))
  local.append(fk(part['rows']))
 assembled=call('chunk',dict(operation='assemble',bundle=bundle))
 assert assembled['manifest_verified'] and assembled['table_sha256']==sha(canon(table)) and canon(assembled['table'])==canon(table)
 # Negative tests on valid exact bundle; no mutation of original.
 missing=copy.deepcopy(bundle);missing['chunks'].pop();call('chunk',dict(operation='assemble',bundle=missing),2)
 reordered=copy.deepcopy(bundle);reordered['chunks'].reverse();call('chunk',dict(operation='assemble',bundle=reordered),2)
 return dict(local=local,global_audit=fk(assembled['table']['rows']),full_table_sha256=assembled['table_sha256'])
good=model(0.0);bad=model(0)
assert good['local']==bad['local']  # full local receipts, not merely counts
assert good['global_audit']['counts']['parents']['unique']==4
assert good['global_audit']['counts']['children']['valid']==4
assert bad['global_audit']['counts']['parents']['duplicate']==2
assert bad['global_audit']['counts']['children']['ambiguous']==2
assert bad['global_audit']['duplicate_parent_indices']==[[0,2]]
print(canon(dict(schema='lattice.evidence.partition_global_fk.v1',typed_distinct=good,global_duplicate=bad,calls=calls,oracle='literal JSON typed tokens and full multiplicity, per supplied synthetic partition and joined rows',product_credit=0,host_or_deployment_verified=False)).decode())
