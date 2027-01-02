"""Exact same-physical-document joint support of two explicit ancestor thresholds."""
import base64,hashlib,json,math,os,re,subprocess,sys,tempfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
A='portable_lattice/l15/ancestor-document-thresholds/thresholds.py'
C='portable_lattice/l15/source-bound-joint/source_bound.py'
PINS=(
(A,11699,'48cef3b2f3ef401dd9cc7b42bece5dab7055a944d50395fce19f9b101723de0c'),
('portable_lattice/l15/ancestor-context-support/ancestor.py',14640,'9942cd437ba587f1a2305bf09da69e1029c1e6277a5717e4df02c876abd88e17'),
('portable_lattice/l15/nested_shape.py',7604,'04ce1ba4d5ec6043aa5c82aa81e2fced4d2171c93873438e58ebe828b9dd125d'),
('portable_lattice/l15/parent-context/parent_context.py',14677,'d518f6da7a4e205b5fd39d5d564f6b943eebb196eed678002536d5a94a77dae4'),
('portable_lattice/l15/parent-joint-support/joint_support.py',8941,'4b1397e3925cb4d41d3c8acdce7cb1a92e75b5d42d2ba228f9a853042816f05e'),
(C,11506,'edea918877f3ff98d48fd834e9a31cf8fbd960a49bc9bf3b614141a068f9e1c6'),
('portable_lattice/l16/chunk-stream/stream_quarantine.py',6403,'9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d'),
('portable_lattice/l16/quarantine.py',4694,'7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0'),
('portable_lattice/l16/stream-resume/stream_resume.py',9453,'88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0'))
MAX=4*1024*1024+8192
def need(x):
 if not x:raise ValueError()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=17 and s!='-0');v=int(s);need(abs(v)<2**53);return v
def inner_int(s):need(len(s)<=17);v=int(s);need(abs(v)<2**53);return v
def real(s):need(len(s)<=512);v=float(s);need(math.isfinite(v));return v
def no(_):raise ValueError()
def inner(s):return json.loads(s,object_pairs_hook=unique,parse_int=inner_int,parse_float=real,parse_constant=no)
def rate(a,b):return dict(numerator=a,denominator=b) if b else None
def pins():
 out=[]
 for r,n,h in PINS:
  p=ROOT/r;need(not p.is_symlink())
  with p.open('rb') as f:b=f.read(n+1)
  need(len(b)==n and sha(b)==h);out.append((r,b))
 return out
def hex64(x):need(type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None);return x
def actual(l,r):
 saved=pins()
 with tempfile.TemporaryDirectory(prefix='l15-paired-ancestors-') as t:
  root=Path(t)
  for rel,b in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  def run(entry,q,h,cap,schema):
   raw=canon(q);need(len(raw)<=2*1024*1024+2048)
   p=subprocess.run([sys.executable,'-I','-B',str(root/entry)],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=420)
   need(p.returncode==0 and not p.stderr and len(p.stdout)<=cap and sha(p.stdout)==hex64(h))
   o=inner(p.stdout);need(canon(o)+b'\n'==p.stdout and o['schema']==schema and o['request_sha256']==sha(raw));return o
  a,b=[run(A,z['request'],z['stdout_sha256'],1024*1024,'pocket.lattice.l15.ancestor_document_thresholds.v1') for z in (l,r)]
  g=l['request']['g_request'];c=run(C,g['c_request'],g['c_stdout_sha256'],4*1024*1024,'pocket.lattice.l15.source_bound_joint_support.v1')
 return a,b,c
def docs(q,info,field):
 raw=bytearray()
 for ch in q['prefix']['chunks']+q['suffix_chunks']:
  v=base64.b64decode(ch['base64'],validate=True);need(base64.b64encode(v).decode()==ch['base64'] and ch['offset']==len(raw) and ch['length']==len(v) and ch['sha256']==sha(v) and len(raw)+len(v)<=262144);raw+=v
 need(len(raw)==q['total_bytes']==info['source_bytes'] and sha(raw)==q['source_sha256']==info['source_sha256'])
 # Physical LF split, final nonempty unterminated line only. Never infer an accepted doc from rejected rows.
 b=bytes(raw);segments=b.split(b'\n');lines=[x+b'\n' for x in segments[:-1]]+([segments[-1]] if segments[-1] else [])
 ok={v['physical_line']:v for v in info['accepted_document_bindings']};bad={v['physical_line']:v for v in info['rejected_lines']}
 need(len(ok)==len(info['accepted_document_bindings']) and len(bad)==len(info['rejected_lines']) and set(ok).isdisjoint(bad) and set(ok)|set(bad)==set(range(1,len(lines)+1)) and len(lines)<=256)
 need(info['counts']==dict(lines=len(lines),accepted=len(ok),rejected=len(bad)))
 inventory=[];out=[];off=0
 for j,line in enumerate(lines,1):
  v=dict(line=j,length=len(line),offset=off,sha256=sha(line));off+=len(line)
  if j in bad:
   need(bad[j]['physical_line_sha256']==v['sha256']);inventory.append(dict(v,status='rejected',reason=bad[j]['reason']));continue
  envelope=inner(line.decode('utf8','strict'));need(type(envelope) is dict and type(envelope[field]) is str)
  doc=inner(envelope[field]);out.append(doc);need(ok[j]==dict(accepted_document_ordinal=len(out),physical_line=j,physical_line_sha256=v['sha256'],document_sha256=sha(canon(doc))))
  inventory.append(dict(v,status='accepted'))
 need(off==len(raw) and sha(canon(out))==info['accepted_documents_sha256'] and sha(canon(inventory))==info['complete_line_inventory_sha256'])
 return out,len(bad)
def walk(doc,path):
 values=[doc]
 for node in path:
  nxt=[]
  for v in values:
   if 'key' in node:
    if type(v) is dict and node['key'] in v:nxt.append(v[node['key']])
   elif type(v) is list:
    if 'index' in node:
     if 0<=node['index']<len(v):nxt.append(v[node['index']])
    else:nxt.extend(v)
  values=nxt
 return values
def qualifies(p,contracts,keys,mode):
 for key in keys:
  c=contracts[key]
  if mode=='present':ok=key in p
  elif mode=='nonnull':ok=key in p and p[key] is not None
  elif key not in p:ok=not c['required']
  elif p[key] is None:ok=c['nullable']
  else:
   val=p[key];ok=type(val) is {'string':str,'integer':int,'real':float,'boolean':bool,'array':list,'object':dict}[c['allowed_kind']]
   if ok and c['cardinality'] is not None:ok=c['cardinality']['min']<=len(val)<=c['cardinality']['max']
  if not ok:return False
 return True
def membership(documents,z,report,rejected):
 q=z['request'];g=q['g_request'];c=g['c_request'];path=c['parent_path'];cut=g['ancestor_prefix_length'];contracts={v['key']:v for v in c['child_contracts']};keys=c['witness_subset']['keys'];mode=c['witness_subset']['mode']
 thresholds=q['thresholds'];idx=z['threshold_index'];hist=Counter();patterns=Counter();elig=set();qual=set()
 for j,doc in enumerate(documents):
  n=k=0
  for ancestor in walk(doc,path[:cut]):
   if type(ancestor) not in (list,dict):continue
   ps=[p for p in walk(ancestor,path[cut:]) if type(p) is dict]
   if ps:n+=1;k+=any(qualifies(p,contracts,keys,mode) for p in ps)
  hist[n,k]+=1
  if not n:continue
  elig.add(j);flags=tuple((x['min_count'] is None or k>=x['min_count']) and (x['min_fraction'] is None or k*x['min_fraction']['denominator']>=n*x['min_fraction']['numerator']) for x in thresholds)
  patterns[flags]+=1
  if flags[idx]:qual.add(j)
 need(report['accepted_documents']==len(documents) and report['rejected_lines']==rejected and report['documents_with_eligible_ancestor']==len(elig) and report['documents_without_eligible_ancestor']==len(documents)-len(elig))
 need(report['eligible_ancestor_containers']==sum(n*v for (n,k),v in hist.items()) and report['qualifying_ancestor_containers']==sum(k*v for (n,k),v in hist.items()))
 need(report['document_histogram']==[dict(eligible_ancestors=n,qualifying_ancestors=k,document_count=v) for (n,k),v in sorted(hist.items())])
 need(report['pattern_counts']==[dict(satisfied=list(f),document_count=v) for f,v in sorted(patterns.items())] and report['all_thresholds_qualifying_documents']==patterns[(True,)*len(thresholds)])
 expected=[]
 for i,t in enumerate(thresholds):
  n=sum(v for f,v in patterns.items() if f[i]);expected.append(dict(threshold=t,qualifying_documents=n,rate=rate(n,len(elig))))
 need(expected==report['thresholds'] and len(qual)==expected[idx]['qualifying_documents'])
 return elig,qual
def audit(q):
 need(type(q) is dict and set(q)=={'left','right'} and len(canon(q))<=MAX);l,r=q['left'],q['right']
 for z in (l,r):
  need(type(z) is dict and set(z)=={'request','stdout_sha256','threshold_index'} and type(z['threshold_index']) is int and 0<=z['threshold_index']<len(z['request']['thresholds']))
 gs=[z['request']['g_request'] for z in (l,r)];cs=[g['c_request'] for g in gs]
 for k in ('before_resume','after_resume','document_field'):need(canon(cs[0][k])==canon(cs[1][k]))
 def criterion(g):
  c=g['c_request'];return canon(dict(path=c['parent_path'],cut=g['ancestor_prefix_length'],contracts=sorted(c['child_contracts'],key=lambda x:x['key']),subset=sorted(c['witness_subset']['keys']),mode=c['witness_subset']['mode']))
 need(criterion(gs[0])!=criterion(gs[1]))
 a,b,c=actual(l,r);out={}
 for s in ('before','after'):
  documents,rejected=docs(cs[0][s+'_resume'],c['sources'][s],cs[0]['document_field'])
  le,lq=membership(documents,l,a['sides'][s],rejected);re,rq=membership(documents,r,b['sides'][s],rejected)
  both=le&re;shared_l=lq&both;shared_r=rq&both;joint=shared_l&shared_r
  counts=dict(both=len(joint),left_only=len(shared_l-shared_r),right_only=len(shared_r-shared_l),neither=len(both-(shared_l|shared_r)))
  need(sum(counts.values())==len(both) and lq&rq==joint)
  out[s]=dict(accepted_documents=len(documents),rejected_lines=rejected,shared_eligible=len(both),left_only_eligible=len(le-re),right_only_eligible=len(re-le),neither_eligible=len(documents)-len(le|re),left_qualifying=len(lq),right_qualifying=len(rq),left_exclusive_qualifying=len(lq-re),right_exclusive_qualifying=len(rq-le),shared_qualified_cells=counts,joint_qualifying=len(joint),joint_rate=rate(len(joint),len(both)))
 return dict(schema='pocket.lattice.l15.paired_ancestor_document_support.v1',request_sha256=sha(canon(q)),left_stdout_sha256=l['stdout_sha256'],right_stdout_sha256=r['stdout_sha256'],sides=out,scope='Same accepted physical document within each supplied snapshot, explicit ancestor thresholds only. No identity across snapshots, inferred schema, source truth or actual selection.',cross_snapshot_identity_inferred=False,source_authenticity_verified=False,source_completeness_verified=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX+1);need(len(raw)<=MAX)
  q=json.loads(raw.decode('utf8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no)
  out=canon(audit(q))+b'\n';need(len(out)<=16384);sys.stdout.buffer.write(out);return 0
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):
  print('{"error":"INVALID_PAIRED_ANCESTOR_DOCUMENT_SUPPORT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
