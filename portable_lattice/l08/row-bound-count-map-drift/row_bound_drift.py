"""Bound literal two-snapshot typed occurrence counts to fixed descriptive drift."""
import hashlib,json,math,os,re,subprocess,sys,tempfile
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
D='portable_lattice/l08/count-map-drift/count_map_drift.py'
PINS=(('portable_lattice/l08/crosswalk.py',6323,'c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee'),('portable_lattice/l08/version-mass/version_mass.py',7739,'c04c887231aa8a8b64ec11b576ef840269bb01d950f06f51ebf29d083ab37a72'),(D,9483,'2fdb37313e747a50340e81163aab38c8aaef6dcba23960423b216c9aff40cde4'))
MAX_INPUT=8*1024*1024;MAX_OUTPUT=1024*1024
class PinError(ValueError):pass
def need(v):
 if not v:raise ValueError('INVALID_ROW_BOUND_DRIFT')
def exact(o,k):need(type(o) is dict and set(o)==set(k))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=620);return int(s)
def real(s):
 need(len(s)<=620);v=float(s);need(math.isfinite(v) and not(v==0 and math.copysign(1,v)<0));return v
def no(_):raise ValueError('INVALID_ROW_BOUND_DRIFT')
def text(v):need(type(v) is str and len(v.encode('utf-8','strict'))<=512);return v
def typed(v):
 if type(v) is bool:return ('boolean',v)
 if type(v) is int:need(v.bit_length()<=2048);return ('integer',v)
 if type(v) is float:need(math.isfinite(v) and not(v==0 and math.copysign(1,v)<0));return ('real',v)
 if type(v) is str:return ('string',text(v))
 raise ValueError('INVALID_ROW_BOUND_DRIFT')
def vocab(v):
 need(type(v) is list and 1<=len(v)<=256);out=list(map(typed,v));need(len(set(out))==len(out));return out
def count(rows,field,src):
 need(type(rows) is list and len(rows)<=1000)
 counts=Counter({x:0 for x in src});summary=dict(rows=len(rows),counted=0,absent=0,null=0,outside_vocab=0)
 for row in rows:
  need(type(row) is dict and len(row)<=64)
  for k,v in row.items():
   text(k)
   if v is not None:typed(v)
  if field not in row:summary['absent']+=1
  elif row[field] is None:summary['null']+=1
  else:
   k=typed(row[field])
   if k not in counts:summary['outside_vocab']+=1
   else:counts[k]+=1;summary['counted']+=1
 need(sum(counts.values())==summary['counted'] and sum(n for k,n in summary.items() if k!='rows')==len(rows))
 return counts,summary
def hexhash(v):need(type(v) is str and re.fullmatch('[0-9a-f]{64}',v) is not None)
def domain(q,src,counts,source_vocab):
 exact(q,('earlier','later'));maps=[]
 fields=('source_vocab','target_vocab','before_version','after_version','cardinality','edges','counts')
 for side,c in zip(('earlier','later'),counts):
  v=q[side];exact(v,('request','stdout_sha256'));hexhash(v['stdout_sha256']);a=v['request'];exact(a,fields)
  need(canon(a['source_vocab'])==canon(source_vocab));given={};need(type(a['counts']) is list and len(a['counts'])==len(src))
  for x in a['counts']:
   exact(x,('category','count'));k=typed(x['category']);n=x['count'];need(k in c and k not in given and type(n) is int and n>=0);given[k]=n
  need(given==c)
 a=q['earlier']['request'];b=q['later']['request']
 need(canon({k:v for k,v in a.items() if k!='counts'})==canon({k:v for k,v in b.items() if k!='counts'}))
 dst=vocab(a['target_vocab']);ss=set(src);ds=set(dst);old,new=a['before_version'],a['after_version']
 need(text(old).strip() and text(new).strip() and old!=new and a['cardinality'] in ('one_to_one','many_to_one'))
 need(type(a['edges']) is list and 1<=len(a['edges'])<=2048)
 maps=[{},{}]
 for e in a['edges']:
  exact(e,('source','target','version'));x,y=typed(e['source']),typed(e['target']);need(x in ss and y in ds and e['version'] in (old,new));m=maps[int(e['version']==new)];need(x not in m);m[x]=y
 for m in maps:
  need(set(m)==ss and set(m.values())==ds)
  if a['cardinality']=='one_to_one':need(len(m)==len(ds))
 return dst,maps
def expected(q,src,dst,maps,counts):
 c0,c1=counts;m0,m1=maps
 def totals(m,c):
  out={y:0 for y in dst}
  for x in src:out[m[x]]+=c[x]
  return out
 e0,e1,l0,l1=(totals(m,c) for c,m in ((c0,m0),(c0,m1),(c1,m0),(c1,m1)))
 targets=[]
 for i,y in enumerate(dst):
  a,b,c,d=e0[y],e1[y],l0[y],l1[y];co,cn,mo,mn=c-a,d-b,b-a,d-c
  need(co+mn==cn+mo==d-a)
  targets.append(dict(target_ordinal=i,earlier_counts_earlier_map=a,earlier_counts_later_map=b,later_counts_earlier_map=c,later_counts_later_map=d,net_endpoint_change=d-a,count_effect_earlier_map=co,count_effect_later_map=cn,map_effect_earlier_counts=mo,map_effect_later_counts=mn,interaction=cn-co,symmetric_count_effect=str(Fraction(co+cn,2)),symmetric_map_effect=str(Fraction(mo+mn,2))))
 n0,n1=sum(c0.values()),sum(c1.values())
 need(sum(x['net_endpoint_change'] for x in targets)==n1-n0)
 return dict(schema='pocket.lattice.l08.count_map_drift.v1',scope='Exact descriptive arithmetic over two supplied typed count vectors and map versions; cross-projections are not observed intermediate states or causal attribution.',input_sha256=sha(canon(q)),earlier_stdout_sha256=q['earlier']['stdout_sha256'],later_stdout_sha256=q['later']['stdout_sha256'],source_count=len(src),target_count=len(dst),earlier_total_mass=n0,later_total_mass=n1,net_total_change=n1-n0,targets=targets,target_labels_disclosed=False,source_vectors_disclosed=False,causal_attribution_verified=False,intermediate_states_observed=False,automatic_remap_performed=False)
def run(q,h,want):
 saved=[]
 for rel,n,digest in PINS:
  try:
   p=ROOT/rel
   if p.is_symlink():raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=digest:raise PinError()
  saved.append((rel,b))
 with tempfile.TemporaryDirectory(prefix='l08-row-drift-') as t:
  root=Path(t)
  for rel,b in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  r=subprocess.run([sys.executable,'-I','-B',str(root/D)],input=canon(q),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=180)
 need(r.returncode==0 and not r.stderr and len(r.stdout)<=MAX_OUTPUT and sha(r.stdout)==h and r.stdout==canon(want)+b'\n')
def audit(q):
 exact(q,('source_vocab','category_field','earlier_rows','later_rows','drift_request','drift_stdout_sha256'));need(len(canon(q))<=MAX_INPUT)
 src=vocab(q['source_vocab']);field=text(q['category_field']);need(bool(field))
 c0,s0=count(q['earlier_rows'],field,src);c1,s1=count(q['later_rows'],field,src)
 complete=all(s['rows']==s['counted'] for s in (s0,s1))
 out=dict(schema='pocket.lattice.l08.row_bound_drift.v1',scope='Exact supplied synthetic flat-row occurrences; not entity linkage, population, cause, or automatic remap.',input_sha256=sha(canon(q)),earlier_rows_sha256=sha(canon(q['earlier_rows'])),later_rows_sha256=sha(canon(q['later_rows'])),source_count=len(src),earlier=s0,later=s1,drift_invoked=False,drift_verified=False,drift_stdout_sha256=None,targets=None,raw_rows_disclosed=False,source_vectors_disclosed=False,target_labels_disclosed=False,identity_inferred=False,population_or_causality_inferred=False,automatic_remap_performed=False)
 if not complete:
  need(q['drift_request'] is None and q['drift_stdout_sha256'] is None)
  return out
 d=q['drift_request'];h=q['drift_stdout_sha256'];hexhash(h)
 dst,maps=domain(d,src,(c0,c1),q['source_vocab']);want=expected(d,src,dst,maps,(c0,c1));run(d,h,want)
 out.update(drift_invoked=True,drift_verified=True,drift_stdout_sha256=h,targets=want['targets'])
 return out
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
  b=canon(audit(q))+b'\n';need(len(b)<=MAX_OUTPUT);sys.stdout.buffer.write(b);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_ROW_BOUND_DRIFT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
