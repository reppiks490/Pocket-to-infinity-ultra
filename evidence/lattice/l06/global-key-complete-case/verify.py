"""Fixed synthetic evidence-only L14-P -> L06 complete-case admission."""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PINS=json.loads((ROOT/'SOURCE_PINS.json').read_text())
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
for s in PINS:
 p=ROOT/s['path'];assert p.is_file() and not p.is_symlink()
 b=p.read_bytes();assert len(b)==s['size'] and sha(b)==s['sha256']
paths={'fk':'portable_lattice/l07/foreign_key_audit.py','gate':'portable_lattice/l14/global-key-admission/global_key.py','frontier':'portable_lattice/l06/observed-frontier/observed_frontier.py'}
calls=[]
def call(stage,q,code=0):
 if stage=='chunk':args=[sys.executable,'-B','-s','-m','portable_lattice.l14.chunks.chunk_transport']
 else:args=[sys.executable,'-I','-B',str(ROOT/paths[stage])]
 inp=canon(q);r=subprocess.run(args,cwd=ROOT,input=inp,env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONHASHSEED':'0'},capture_output=True,timeout=60)
 assert r.returncode==code,(stage,r.returncode,r.stderr)
 assert (bool(r.stdout),bool(r.stderr))==((True,False) if code==0 else (False,True))
 calls.append(dict(stage=stage,request_sha256=sha(inp),stdout_sha256=sha(r.stdout),stderr_sha256=sha(r.stderr),exit=code))
 return r.stdout
def model(keys,signals,optional,size):
 rows=[[a,b,x,y] for (a,b),x,y in zip(keys,signals,optional)]
 table={'headers':['parent','child','signal','optional'],'rows':rows}
 bundle=json.loads(call('chunk',dict(operation='split',table=table,max_chunk_rows=size)))
 assembled=json.loads(call('chunk',dict(operation='assemble',bundle=bundle)))
 assert assembled['manifest_verified'] and canon(assembled['table'])==canon(table)
 rows=assembled['table']['rows'];pins=[]
 for ch in bundle['chunks']:
  part=rows[ch['offset']:ch['offset']+ch['count']]
  pins.append(sha(call('fk',dict(parents=[{'id':r[0]} for r in part],children=[{'ref':r[1]} for r in part],parent_keys=['id'],child_keys=['ref']))))
 request=dict(bundle=bundle,expected_table_sha256=assembled['table_sha256'],parent_column=0,child_column=1,local_stdout_sha256=pins)
 gb=call('gate',request);gate=json.loads(gb)
 # Project exactly two declared supplied non-key columns, never reconstruct values.
 projected=[dict(signal=r[2],optional=r[3]) for r in rows]
 f=dict(required_columns=['signal'],candidates=[dict(column='optional',cost=1)],strata=[dict(stratum_id='synthetic',minimum_complete=1,rows=projected)])
 raw=call('frontier',f);frontier=json.loads(raw)
 required=sum(r['signal'] is not None for r in projected)
 both=sum(r['signal'] is not None and r['optional'] is not None for r in projected)
 assert frontier['required_complete_support']==[required]
 subsets=[s for s in frontier['global_frontier'] if s['optional_columns']==['optional']]
 assert len(subsets)==1 and subsets[0]['complete_support']==[both] and frontier['feasible_subset_count']==2
 # Explicit fixed evidence rule. A mathematically valid frontier can be
 # evaluated independently but cannot be admitted when global integrity fails.
 admitted=sha(raw) if gate['global_qualified'] else None
 call('gate',dict(request,local_stdout_sha256=['0'*64]*len(pins)),2)
 call('gate',dict(request,expected_table_sha256='0'*64),2)
 return dict(table_sha256=assembled['table_sha256'],local_pins=pins,local_qualified=gate['local_qualified'],global_qualified=gate['global_qualified'],global_counts=gate['global_counts'],gate_stdout_sha256=sha(gb),diagnostic_frontier_sha256=sha(raw),required_support=required,optional_support=both,admitted_frontier_sha256=admitted,admission_status='qualified' if admitted is not None else 'withheld_global_key_failure')
a=model([(0,0),(False,False),(0.0,0.0),(1,1)],[0,False,'',1],[0,None,False,''],2)
b=model([(0,0),(False,False),(0,0),(1,1)],[0,False,'',1],[0,None,False,''],2)
c=model([(1,2),(2,1)],[0,False],[None,''],1)
assert a['local_pins']==b['local_pins'] and a['local_qualified'] and b['local_qualified']
assert a['diagnostic_frontier_sha256']==b['diagnostic_frontier_sha256']
assert a['required_support']==b['required_support']==4 and a['optional_support']==b['optional_support']==3
assert a['global_qualified'] and not b['global_qualified'] and a['admitted_frontier_sha256'] is not None and b['admitted_frontier_sha256'] is None
assert c['global_qualified'] and not c['local_qualified'] and c['admitted_frontier_sha256'] is not None
print(canon(dict(schema='lattice.evidence.global_key_complete_case_admission.v1',distinct=a,duplicate=b,cross_partition=c,calls=calls,product_credit=0,host_or_deployment_verified=False)).decode())
