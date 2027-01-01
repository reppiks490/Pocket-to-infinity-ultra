"""Exact declared window membership partition of named mathematical support."""
import hashlib,json,os,re,subprocess,sys,tempfile
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ('portable_lattice/l18/named-pair-support/named.py', 8234, 'ca88a545a8ea6966996c91d328a6ae14dc90875fdefef4da4de21a46706decb5'),
 ('portable_lattice/l18/paired-group-survival/paired_group_survival.py', 7399, '62377ee4b48fb201fa0b76c5056b8ce1ae7c9aeafdc588832c3839aa942fa9a1'),
 ('portable_lattice/l18/version-frontier-delta/version_frontier_delta.py', 11656, '29f65e0dd41bb24b90b3bbb640c37a6c62d90d807a901fcb1cd69a4853488df1'),
 ('portable_lattice/l18/dependence-frontier/group_frontier.py', 9554, '812e6965acbd8d3c5e13be35b93078dfc79f892c05a2c51983bc0bf26dab1e57'),
 ('portable_lattice/l18/frontier/frontier.py', 5828, '12459756e223d8971ee047c888820ee762b8168b49bf43a1d6e213b51668d6c0'),
 ('portable_lattice/l18/intervals/bounds_audit.py', 6536, '2d2b5c13d83fc82d2ff1873639a2c9ed9ee9f6c1decb132b9fb154911e3e1cf8'),
 ('portable_lattice/l18/reconcile.py', 5846, 'd8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8'),
 ('portable_lattice/l18/named-query-coexistence/coexistence.py', 8006, '372e5bcf3b2f5f0da2e4365ab12d7c25c12590665eef7b1b69de06ed93f7999a'),
 ('portable_lattice/l18/named-interval-containment/containment.py', 9101, '5000dcee110f24203311259da060678b685a5ca4f23d26cd8d08b18ab8d08c07'),
)
K=PINS[-1][0];MAX_K=4196352;MAX_IN=4*1024*1024+8192;MAX_OUT=128*1024;MAX_ATOMS=531
class PinError(ValueError):pass
def check(ok):
 if not ok:raise ValueError('INVALID_NAMED_WINDOW_PARTITION')
def keys(x,k):check(type(x) is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(x):check(type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None);return x
def unique(pairs):
 d={}
 for k,v in pairs:check(k not in d);d[k]=v
 return d
def no(_):raise ValueError('INVALID_NAMED_WINDOW_PARTITION')
def decimal(v):
 check(type(v) is str and re.fullmatch(r'[+-]?[0-9]{1,32}(?:\.[0-9]{1,32})?',v) is not None);return F(v)
def interval(v):
 keys(v,('lower','upper','lower_closed','upper_closed'));a,b=decimal(v['lower']),decimal(v['upper']);l,u=v['lower_closed'],v['upper_closed']
 check(type(l) is bool and type(u) is bool and (a<b or a==b and l and u));return a,b,l,u
def contains(z,x):
 a,b,l,u=z;return (a<x or a==x and l) and (x<b or x==b and u)
def subset(z,b):
 a,c,l,u=z;x,y,L,U=b
 return x<=a<=c<=y and (a!=x or not l or L) and (c!=y or not u or U)
def pins():
 buffers=[]
 for rel,n,h in PINS:
  p=ROOT/rel
  try:
   if p.is_symlink() or p.parent.is_symlink():raise PinError()
   with p.open('rb') as f:b=f.read(n+1)
  except OSError:raise PinError() from None
  if len(b)!=n or sha(b)!=h:raise PinError()
  buffers.append((rel,b))
 return buffers
def actual(qs):
 buffers=pins();out=[]
 with tempfile.TemporaryDirectory(prefix='l18-named-window-partition-') as td:
  root=Path(td)
  for rel,b in buffers:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  for q,h in qs:
   raw=canon(q);check(len(raw)<=MAX_K and pin(h))
   r=subprocess.run([sys.executable,'-I','-B',str(root/K)],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=210)
   check(r.returncode==0 and not r.stderr and len(r.stdout)<=65536 and sha(r.stdout)==h)
   report=json.loads(r.stdout);check(canon(report)+b'\n'==r.stdout and report['schema']=='pocket.lattice.l18.named_interval_containment.v1' and report['input_sha256']==sha(raw) and report['coexistence_stdout_sha256']==q['coexistence_stdout_sha256'])
   check(all(report[x] is False for x in ('source_truth_verified','source_ranking_performed','coordinate_selected','group_equivalence_inferred')));out.append(report)
 return out
def model(req):
 named=req['named_request'];f=named['paired'];names=sorted(req['query_names']);check(2<=len(names)<=8 and len(set(names))==len(names))
 choices={z['name']:{(x['old_group_id'],x['new_group_id']) for x in z['pairs']} for z in named['queries']}
 check(all(x in choices for x in names))
 pairs={(x['old_group_id'],x['new_group_id']) for x in f['group_pairs']}
 sides=[];cuts=set()
 for s in ('old','new'):
  d=f['version_request'][s]['frontier_request'];mp={x['source_id']:x['dependence_group_id'] for x in d['source_groups']};rows=[]
  for x in d['claims']:
   a,b=decimal(x['lower']),decimal(x['upper']);check(a<=b);cuts.update((a,b));rows.append((mp[x['source_id']],a,b))
  check(1<=len(rows)<=64);sides.append(rows)
 check(1<=len(cuts)<=256)
 return names,[choices[x] for x in names],pairs,sides,sorted(cuts)
def support(x,choices,pairs,sides):
 o,n=[{g for g,a,b in rows if a<=x<=b} for rows in sides];active={(a,b) for a,b in pairs if a in o and b in n}
 bits=tuple(z<=active for z in choices);return bits+(all(bits),)
def grid(base,cuts):
 a,b,l,u=base;xs=sorted({a,b}|{v for v in cuts if a<v<b});rows=[]
 for i,v in enumerate(xs):
  if contains(base,v):rows.append((v,v,v))
  if i+1<len(xs):
   w=xs[i+1];rows.append((v,w,(v+w)/2))
 check(rows and len(rows)<=MAX_ATOMS);return rows
def stats(rows,flags):
 width=F(0);components=single=points=spans=0;start=end=None
 for (a,b,x),ok in zip(rows,flags):
  if ok:
   width+=b-a;points+=a==b;spans+=a<b
   if start is None:start=a;components+=1
   end=b
  elif start is not None:
   single+=start==end;start=end=None
 if start is not None:single+=start==end
 return dict(coordinate_width=str(width),component_count=components,singleton_count=single,point_atom_count=points,open_span_atom_count=spans)
def topology(v):return {k:v[k] for k in ('coordinate_width','component_count','singleton_count')}
def addstats(values):return (sum(F(v['coordinate_width']) for v in values),sum(v['point_atom_count'] for v in values),sum(v['open_span_atom_count'] for v in values))
def totals(v):return addstats([v])
def analyses(rows,flags,in_hull,bits,number):
 valid=[a and b for a,b in zip(flags,in_hull)]
 out=[]
 for j in range(number+1):
  if not any(valid):out.append(dict(support=None,gap=None));continue
  selected=[a and v[j] for a,v in zip(valid,bits)];gap=[a and not v[j] for a,v in zip(valid,bits)]
  x,y=stats(rows,selected),stats(rows,gap);check(addstats([x,y])==totals(stats(rows,valid)));out.append(dict(support=x,gap=y))
 return out
def k_report(rows,fl,inside,bits,number,z,hull,global_ok,actual_report):
 geom=stats(rows,fl);valid=[a and b for a,b in zip(fl,inside)];outside=[a and not b for a,b in zip(fl,inside)]
 hgeom=stats(rows,valid);ogeom=stats(rows,outside);check(addstats([hgeom,ogeom])==totals(geom))
 available=any(valid);wholly=subset(z,hull);a=analyses(rows,fl,inside,bits,number)
 def expected(v):
  if not available:return dict(in_hull_support_nonempty=None,in_hull_contained=None,whole_interval_contained=None,support=None,gap=None)
  s,g=topology(v['support']),topology(v['gap']);contained=g['component_count']==0
  return dict(in_hull_support_nonempty=s['component_count']>0,in_hull_contained=contained,whole_interval_contained=contained if wholly else None,support=s,gap=g)
 d=dict(hull_status='inside' if wholly else 'partial' if available else 'outside',in_hull_nonempty=available,requested_coordinate_width=str(z[1]-z[0]),in_hull_coordinate_width=hgeom['coordinate_width'] if available else None,queries=[dict(query_ordinal=j,**expected(x)) for j,x in enumerate(a[:-1])],all_nominated=expected(a[-1]),global_coexistence=global_ok)
 check(all(actual_report[k]==v for k,v in d.items()))
 return dict(geometry=geom,in_hull=hgeom,outside_hull=ogeom),a
def audit(q):
 keys(q,('base_request','base_stdout_sha256','windows'));bq=q['base_request'];keys(bq,('coexistence_request','coexistence_stdout_sha256','interval'));base=interval(bq['interval']);windows=q['windows'];check(type(windows) is list and 1<=len(windows)<=4)
 ws=[];requests=[(bq,pin(q['base_stdout_sha256']))]
 for w in windows:
  keys(w,('interval','containment_stdout_sha256'));z=interval(w['interval']);check(subset(z,base));ws.append(z)
  requests.append((dict(coexistence_request=bq['coexistence_request'],coexistence_stdout_sha256=bq['coexistence_stdout_sha256'],interval=w['interval']),pin(w['containment_stdout_sha256'])))
 reports=actual(requests)
 names,choices,pairs,sides,xs=model(bq['coexistence_request']);n=len(names);hull=(xs[0],xs[-1],True,True)
 global_ok=any(support(x,choices,pairs,sides)[-1] for x in xs+[ (a+b)/2 for a,b in zip(xs,xs[1:])])
 rows=grid(base,set(xs)|{a for z in ws for a in z[:2]})
 inside=[contains(hull,x) for _,_,x in rows]
 bits=[support(x,choices,pairs,sides) if good else (False,)*(n+1) for (_,_,x),good in zip(rows,inside)]
 masks=[sum(1<<i for i,z in enumerate(ws) if contains(z,x)) for _,_,x in rows]
 base_report,base_a=k_report(rows,[True]*len(rows),inside,bits,n,base,hull,global_ok,reports[0])
 window_reports=[];window_a=[]
 for i,z in enumerate(ws):
  fl=[bool(m&(1<<i)) for m in masks]
  d,a=k_report(rows,fl,inside,bits,n,z,hull,global_ok,reports[i+1]);window_reports.append(dict(window_ordinal=i,hull_status=reports[i+1]['hull_status'],**d));window_a.append(a)
 out=[];mask_as=[]
 for m in range(1<<len(ws)):
  fl=[x==m for x in masks];v=[a and b for a,b in zip(fl,inside)];outside=[a and not b for a,b in zip(fl,inside)]
  geom,hgeom,ogeom=stats(rows,fl),stats(rows,v),stats(rows,outside);check(addstats([hgeom,ogeom])==totals(geom))
  a=analyses(rows,fl,inside,bits,n);mask_as.append(a)
  out.append(dict(mask=m,window_count=m.bit_count(),geometry=geom,in_hull=hgeom,outside_hull=ogeom,queries=[dict(query_ordinal=j,**x) for j,x in enumerate(a[:-1])],all_nominated=a[-1]))
 def conserve(chosen,geom,ana):
  for key in ('geometry','in_hull','outside_hull'):
   check(addstats([out[m][key] for m in chosen])==totals(geom[key]))
  for j,x in enumerate(ana):
   for k in ('support','gap'):
    v=[mask_as[m][j][k] for m in chosen if mask_as[m][j][k] is not None]
    check((x[k] is None and not v) or (x[k] is not None and addstats(v)==totals(x[k])))
 conserve(list(range(len(out))),base_report,base_a)
 for i,(geom,a) in enumerate(zip(window_reports,window_a)):conserve([m for m in range(len(out)) if m&(1<<i)],geom,a)
 return dict(schema='pocket.lattice.l18.named_window_partition.v1',base_request_sha256=sha(canon(bq)),base_stdout_sha256=q['base_stdout_sha256'],window_stdout_sha256s=[w['containment_stdout_sha256'] for w in windows],base=dict(hull_status=reports[0]['hull_status'],**base_report),named_query_count=n,window_projections=window_reports,masks=out,global_coexistence=global_ok,conservation_verified=True,scope='Exact caller-declared finite interval membership masks and mathematical named support within supplied hull. Outside remains unavailable, overlap counted once without allocation.',source_truth_verified=False,source_ranking_performed=False,coordinate_selected=False,group_equivalence_inferred=False)
def main():
 try:
  check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_IN+1);check(len(raw)<=MAX_IN)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=no,parse_float=no,parse_constant=no)
  out=canon(audit(q))+b'\n';check(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,UnicodeError,OverflowError,RecursionError,OSError,ZeroDivisionError,subprocess.SubprocessError):print('{"error":"INVALID_NAMED_WINDOW_PARTITION"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
