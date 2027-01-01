"""Exact descriptive two-count/two-map drift decomposition, no causal claims."""
import hashlib,json,math,os,re,subprocess,sys,tempfile
from pathlib import Path
from collections import Counter
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[3]
PINS=(('portable_lattice/l08/crosswalk.py', 6323, 'c59e0b6c08d0a091e56973577ba83f6c73815799a64ab385aa1d91d557259bee'), ('portable_lattice/l08/version-mass/version_mass.py', 7739, 'c04c887231aa8a8b64ec11b576ef840269bb01d950f06f51ebf29d083ab37a72'))
A='portable_lattice/l08/version-mass/version_mass.py';MAX_INPUT=2*1024*1024+4096;MAX_OUTPUT=1024*1024
class PinError(ValueError):pass
def need(x):
 if not x:raise ValueError('INVALID_COUNT_MAP_DRIFT')
def exact(x,k):need(type(x) is dict and set(x)==set(k))
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
 d={}
 for k,v in pairs:need(k not in d);d[k]=v
 return d
def integer(s):need(len(s)<=620);return int(s)
def real(s):
 need(len(s)<=620);v=float(s);need(math.isfinite(v) and not(v==0 and math.copysign(1,v)<0));return v
def no(_):raise ValueError('INVALID_COUNT_MAP_DRIFT')
def typed(v):
 if type(v) is bool:return ('boolean',v)
 if type(v) is int:need(v.bit_length()<=2048);return ('integer',v)
 if type(v) is float:need(math.isfinite(v) and not(v==0 and math.copysign(1,v)<0));return ('real',v)
 if type(v) is str:need(len(v.encode('utf-8','strict'))<=512);return ('string',v)
 raise ValueError('INVALID_COUNT_MAP_DRIFT')
def tag(t):return dict(type=t[0],value=str(t[1]) if t[0]=='integer' else t[1])
def vocab(a):
 need(type(a) is list and 1<=len(a)<=256);v=[typed(x) for x in a];need(len(v)==len(set(v)));return v
def pins():
 out=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if p.is_symlink():raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  out.append((rel,b))
 return out
def run(root,v):
 exact(v,('request','stdout_sha256'));q=v['request'];h=v['stdout_sha256'];need(type(h) is str and re.fullmatch('[0-9a-f]{64}',h) is not None and len(canon(q))<=1024*1024)
 p=subprocess.run([sys.executable,'-I','-B',str(root/A)],input=canon(q),capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=60)
 need(p.returncode==0 and not p.stderr and len(p.stdout)<=2*1024*1024+1 and sha(p.stdout)==h)
 r=json.loads(p.stdout);need(canon(r)+b'\n'==p.stdout and r['schema']=='pocket-lattice-l08-v3-a/1');return r
def domain(a,b):
 fields=('source_vocab','target_vocab','before_version','after_version','cardinality','edges','counts')
 exact(a,fields);exact(b,fields)
 # Deliberately require exact same literal ordered map spec, not
 # semantic alignment guessed across different arrays or versions.
 need(canon({k:a[k] for k in fields if k!='counts'})==canon({k:b[k] for k in fields if k!='counts'}))
 src=vocab(a['source_vocab']);dst=vocab(a['target_vocab']);ss=set(src);ds=set(dst)
 old,new=a['before_version'],a['after_version'];need(type(old) is str and type(new) is str and old!=new and old.strip() and new.strip() and len(old.encode())<=512 and len(new.encode())<=512)
 need(a['cardinality'] in ('one_to_one','many_to_one') and type(a['edges']) is list and 1<=len(a['edges'])<=2048)
 maps=[{},{}]
 for e in a['edges']:
  exact(e,('source','target','version'));x,y=typed(e['source']),typed(e['target']);need(x in ss and y in ds and e['version'] in (old,new));m=maps[int(e['version']==new)];need(x not in m);m[x]=y
 for m in maps:
  need(set(m)==ss and set(m.values())==ds)
  if a['cardinality']=='one_to_one':need(len(m)==len(ds))
 masses=[]
 for q in (a,b):
  c={};need(type(q['counts']) is list and len(q['counts'])==len(src))
  for z in q['counts']:
   exact(z,('category','count'));k=typed(z['category']);n=z['count'];need(k in ss and k not in c and type(n) is int and 0<=n<1<<63);c[k]=n
  need(set(c)==ss);masses.append(c)
 return src,dst,maps,masses
def project(src,dst,m,c):
 # Direct integer sums across each caller-explicit typed preimage.
 return {y:sum(c[x] for x in src if m[x]==y) for y in dst}
def verify(a,r,src,dst,maps,c,v0,v1):
 m0,m1=maps;total=sum(c.values());stable=sum(c[x] for x in src if m0[x]==m1[x]);stable_n=sum(m0[x]==m1[x] for x in src)
 need(r['before_version']==a['before_version'] and r['after_version']==a['after_version'] and r['cardinality']==a['cardinality'] and r['pinned_audit_sha256']==dict((x,h) for x,_,h in PINS)['portable_lattice/l08/crosswalk.py'])
 need(r['total_mass']==total and r['stable_mass']==stable and r['moved_mass']==total-stable and r['source_count']==len(src) and r['target_count']==len(dst) and r['stable_source_count']==stable_n and r['moved_source_count']==len(src)-stable_n)
 want=[dict(target=tag(x),before=v0[x],after=v1[x],delta=v1[x]-v0[x]) for x in sorted(dst)];need(canon(r['target_totals'])==canon(want))
 moved=[dict(source=tag(x),before_target=tag(m0[x]),after_target=tag(m1[x]),count=c[x],moved=m0[x]!=m1[x]) for x in sorted(src)];need(canon(r['source_moves'])==canon(moved))
 matrix=Counter()
 for x in src:matrix[m0[x],m1[x]]+=c[x]
 mr=[dict(before_target=tag(x),after_target=tag(y),mass=n) for (x,y),n in sorted(matrix.items())];need(canon(r['relocation_matrix'])==canon(mr) and sum(matrix.values())==total)
 need(sum(v0.values())==sum(v1.values())==total and all(sum(n for (x,y),n in matrix.items() if x==t)==v0[t] and sum(n for (x,y),n in matrix.items() if y==t)==v1[t] for t in dst))
 for k,m,v in [('before',m0,v0),('after',m1,v1)]:
  collisions=[dict(target=tag(t),sources=[tag(x) for x in sorted(src) if m[x]==t],mass=v[t]) for t in sorted(dst) if sum(m[x]==t for x in src)>1]
  need(canon(r[k+'_collisions'])==canon(collisions) and r[k+'_invertible']==(not collisions))
 splits=[dict(before_target=tag(t),after_targets=[tag(x) for x in sorted({m1[z] for z in src if m0[z]==t})]) for t in sorted(dst) if len({m1[z] for z in src if m0[z]==t})>1]
 merges=[dict(after_target=tag(t),before_targets=[tag(x) for x in sorted({m0[z] for z in src if m1[z]==t})]) for t in sorted(dst) if len({m0[z] for z in src if m1[z]==t})>1]
 need(canon(r['relocation_before_splits'])==canon(splits) and canon(r['relocation_after_merges'])==canon(merges))
def audit(q):
 exact(q,('earlier','later'));need(len(canon(q))<=MAX_INPUT)
 for v in q.values():exact(v,('request','stdout_sha256'))
 a=q['earlier']['request'];b=q['later']['request'];src,dst,maps,counts=domain(a,b)
 saved=pins()
 with tempfile.TemporaryDirectory(prefix='l08-count-map-drift-') as t:
  root=Path(t)
  for rel,raw in saved:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
  ar=run(root,q['earlier']);br=run(root,q['later'])
  need(ar['before_audit_sha256']==br['before_audit_sha256'] and ar['after_audit_sha256']==br['after_audit_sha256'])
  for k in ('before_audit_sha256','after_audit_sha256'):need(type(ar[k]) is str and re.fullmatch('[0-9a-f]{64}',ar[k]) is not None)
  c0,c1=counts;m0,m1=maps;E0,E1,L0,L1=(project(src,dst,m,c) for c,m in ((c0,m0),(c0,m1),(c1,m0),(c1,m1)))
  verify(a,ar,src,dst,maps,c0,E0,E1);verify(b,br,src,dst,maps,c1,L0,L1)
  out=[]
  for k,y in enumerate(dst):
   e0,e1,l0,l1=E0[y],E1[y],L0[y],L1[y];net=l1-e0;co=l0-e0;cn=l1-e1;mo=e1-e0;mn=l1-l0;inter=cn-co
   cs,ms=Fraction(co+cn,2),Fraction(mo+mn,2)
   need(co+mn==cn+mo==cs+ms==net and inter==mn-mo)
   out.append(dict(target_ordinal=k,earlier_counts_earlier_map=e0,earlier_counts_later_map=e1,later_counts_earlier_map=l0,later_counts_later_map=l1,net_endpoint_change=net,count_effect_earlier_map=co,count_effect_later_map=cn,map_effect_earlier_counts=mo,map_effect_later_counts=mn,interaction=inter,symmetric_count_effect=str(cs),symmetric_map_effect=str(ms)))
  e,l=sum(c0.values()),sum(c1.values());delta=l-e
  need(all(sum(x[k] for x in out)==delta for k in ('net_endpoint_change','count_effect_earlier_map','count_effect_later_map')) and all(sum(x[k] for x in out)==0 for k in ('map_effect_earlier_counts','map_effect_later_counts','interaction')) and sum(Fraction(x['symmetric_count_effect']) for x in out)==delta and sum(Fraction(x['symmetric_map_effect']) for x in out)==0)
  return dict(schema='pocket.lattice.l08.count_map_drift.v1',scope='Exact descriptive arithmetic over two supplied typed count vectors and map versions; cross-projections are not observed intermediate states or causal attribution.',input_sha256=sha(canon(q)),earlier_stdout_sha256=q['earlier']['stdout_sha256'],later_stdout_sha256=q['later']['stdout_sha256'],source_count=len(src),target_count=len(dst),earlier_total_mass=e,later_total_mass=l,net_total_change=delta,targets=out,target_labels_disclosed=False,source_vectors_disclosed=False,causal_attribution_verified=False,intermediate_states_observed=False,automatic_remap_performed=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);need(len(raw)<=MAX_INPUT)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=real,parse_constant=no)
  out=canon(audit(q))+b'\n';need(len(out)<=MAX_OUTPUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_COUNT_MAP_DRIFT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
