"""Explicit common-support continuity tolerance on actual cross-context M."""
import hashlib,json,os,re,subprocess,sys,tempfile
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ('portable_lattice/l18/cross-context-named-support/cross_context.py',14072,'123fd7022df92fd8fdf93c65cd6ac41013b7a3a1c576514fc5023b65d7aac736'),
 ('portable_lattice/l18/named-window-partition/partition.py',11621,'e7519b112f674ac5b3d4a7d0441b737dd75908b895e8a8813746758e956b3459'),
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
M=PINS[0][0];MAX_M=2*(4*1024*1024+8192)+32768;MAX_IN=MAX_M+4096;MAX_OUT=2*1024*1024;MAX_ATOMS=1043
class PinError(ValueError):pass
def check(ok):
 if not ok:raise ValueError('INVALID_CONTINUITY_CONTRACT')
def keys(x,k):check(type(x) is dict and set(x)==set(k))
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def pin(x):check(type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None);return x
def unique(pairs):
 d={}
 for k,v in pairs:check(k not in d);d[k]=v
 return d
def no(_):raise ValueError('INVALID_CONTINUITY_CONTRACT')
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
STATES=('supported','gap','unavailable')
def extract(req):
 bq=req['base_request'];i=bq['coexistence_request'];f=i['named_request']['paired'];v=f['version_request'];contexts=set()
 for side in ('old','new'):
  for row in v[side]['frontier_request']['claims']:
   contexts.add(tuple(row[k] for k in ('measurement_id','unit','window_start','window_end')))
 check(len(contexts)==1);ctx=next(iter(contexts))
 return bq,i,ctx
def validate_comparison(q):
 keys(q,('left','right','query_correspondence'))
 for side in ('left','right'):
  keys(q[side],('request','stdout_sha256'));pin(q[side]['stdout_sha256'])
  keys(q[side]['request'],('base_request','base_stdout_sha256','windows'))
 l=q['left']['request'];r=q['right']['request'];lb,li,lc=extract(l);rb,ri,rc=extract(r)
 check(lc[:2]==rc[:2] and lc[2:]!=rc[2:])
 check(canon(lb['interval'])==canon(rb['interval']))
 check(type(l['windows'])is list and 1<=len(l['windows'])<=4 and canon([w['interval'] for w in l['windows']])==canon([w['interval'] for w in r['windows']]))
 base=interval(lb['interval']);ws=[interval(w['interval']) for w in l['windows']];check(all(subset(w,base) for w in ws))
 pairs=q['query_correspondence'];check(type(pairs)is list and 2<=len(pairs)<=8)
 for p in pairs:keys(p,('left_name','right_name'));check(type(p['left_name'])is str and type(p['right_name'])is str)
 ln=sorted(li['query_names']);rn=sorted(ri['query_names'])
 check(len(pairs)==len(ln)==len(rn)==len(set(ln))==len(set(rn)) and sorted(x['left_name'] for x in pairs)==ln and sorted(x['right_name'] for x in pairs)==rn)
 return base,ws,li,ri,[(ln.index(x['left_name']),rn.index(x['right_name'])) for x in pairs]
def classes(rows,s):
 names,choices,pairs,sides,xs,hull=s
 result=[]
 for _,_,x in rows:
  if not contains(hull,x):result.append(('unavailable',)*(len(names)+1))
  else:result.append(tuple('supported' if v else 'gap' for v in support(x,choices,pairs,sides)))
 return result
def compare(rows,fl,a,b,li,ri):
 out=[]
 for x in STATES:
  for y in STATES:
   out.append(dict(left_state=x,right_state=y,**stats(rows,[good and p[li]==x and q[ri]==y for good,p,q in zip(fl,a,b)])))
 check(addstats(out)==totals(stats(rows,fl)))
 return dict(transitions=out)
def actual(q,h):
 buffers=pins();raw=canon(q);check(len(raw)<=MAX_M and pin(h))
 with tempfile.TemporaryDirectory(prefix='l18-reviewed-continuity-') as td:
  root=Path(td)
  for rel,b in buffers:
   p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  r=subprocess.run([sys.executable,'-I','-B',str(root/M)],input=raw,capture_output=True,cwd=root,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=450)
  check(r.returncode==0 and not r.stderr and len(r.stdout)<=MAX_OUT and sha(r.stdout)==h)
  a=json.loads(r.stdout);check(canon(a)+b'\n'==r.stdout and a['schema']=='pocket.lattice.l18.cross_context_named_support.v1' and a['input_sha256']==sha(raw))
  for side in ('left','right'):
   check(a[side+'_request_sha256']==sha(canon(q[side]['request'])) and a[side+'_stdout_sha256']==q[side]['stdout_sha256'])
  check(all(a[k] is False for k in ('source_truth_verified','source_ranking_performed','coordinate_selected','group_equivalence_inferred','actual_measurement_verified','context_chronology_inferred')))
 return a
def fraction(x,bounded=False):
 check(type(x)is str and re.fullmatch(r'(0|[1-9][0-9]{0,63})(?:/[1-9][0-9]{0,63})?',x) is not None)
 v=F(x);check(str(v)==x and (not bounded or v<=1));return v
def integer(s):
 check(re.fullmatch(r'0|[1-9][0-9]{0,3}',s) is not None);v=int(s);check(v<=MAX_ATOMS);return v
def validate_policy(p):
 keys(p,('minimum_common_supported_fraction','maximum_gap_component_width','maximum_gap_singletons','maximum_unavailable_fraction','maximum_unavailable_singletons','zero_width_mode'))
 fraction(p['minimum_common_supported_fraction'],True);fraction(p['maximum_gap_component_width']);fraction(p['maximum_unavailable_fraction'],True)
 check(all(type(p[k])is int and 0<=p[k]<=MAX_ATOMS for k in ('maximum_gap_singletons','maximum_unavailable_singletons')))
 check(p['zero_width_mode'] in ('point_only','withhold'))
def setup(i):
 names,choices,pairs,sides,xs=model(i);return names,choices,pairs,sides,xs,(xs[0],xs[-1],True,True)
def maximum_width(rows,flags):
 best=run=F(0)
 for (a,b,_),ok in zip(rows,flags):
  if ok:run+=b-a;best=max(best,run)
  else:run=F(0)
 return best
def grade(rows,fl,a,b,li,ri,policy):
 avail=[ok and x[li]!='unavailable' and y[ri]!='unavailable' for ok,x,y in zip(fl,a,b)]
 sup=[ok and x[li]=='supported' and y[ri]=='supported' for ok,x,y in zip(avail,a,b)]
 gap=[x and not y for x,y in zip(avail,sup)];unavailable=[x and not y for x,y in zip(fl,avail)]
 g,av,s,ga,u=[stats(rows,v) for v in (fl,avail,sup,gap,unavailable)]
 check(addstats([av,u])==totals(g) and addstats([s,ga])==totals(av))
 w,aw,sw,uw=F(g['coordinate_width']),F(av['coordinate_width']),F(s['coordinate_width']),F(u['coordinate_width'])
 maxgap=maximum_width(rows,gap);check(0<=maxgap<=F(ga['coordinate_width']))
 f=sw/aw if aw else None;uf=uw/w if w else None
 def ratio(v,region,limit,minimum):
  if v is None:return 'point_only' if region['component_count'] and policy['zero_width_mode']=='point_only' else 'undefined'
  return 'pass' if (v>=fraction(limit,True) if minimum else v<=fraction(limit,True)) else 'fail'
 checks=dict(minimum_common_supported_fraction=ratio(f,av,policy['minimum_common_supported_fraction'],True),maximum_gap_component_width='pass' if maxgap<=fraction(policy['maximum_gap_component_width']) else 'fail',maximum_gap_singletons='pass' if ga['singleton_count']<=policy['maximum_gap_singletons'] else 'fail',maximum_unavailable_fraction=ratio(uf,g,policy['maximum_unavailable_fraction'],False),maximum_unavailable_singletons='pass' if u['singleton_count']<=policy['maximum_unavailable_singletons'] else 'fail')
 status='fail' if 'fail' in checks.values() else 'withheld' if not av['component_count'] or 'undefined' in checks.values() else 'pass_available_only' if u['component_count'] else 'pass'
 return dict(geometry=g,available=av,supported=s,gap=ga,unavailable=u,largest_gap_component_width=str(maxgap),common_supported_fraction=None if f is None else str(f),unavailable_fraction=None if uf is None else str(uf),checks=checks,status=status)
def audit(q):
 keys(q,('comparison_request','comparison_stdout_sha256','required_masks','required_queries','policy'))
 c=q['comparison_request'];base,ws,li,ri,mapping=validate_comparison(c);n=len(mapping);nm=1<<len(ws)
 masks=q['required_masks'];queries=q['required_queries'];check(type(masks)is list and 1<=len(masks)<=nm and all(type(i)is int and 0<=i<nm for i in masks) and len(masks)==len(set(masks)))
 check(type(queries)is list and 1<=len(queries)<=n+1 and all((type(i)is int and 0<=i<n) or i=='all_nominated' for i in queries) and len(queries)==len(set(queries)))
 policy=q['policy'];validate_policy(policy)
 prior=actual(c,q['comparison_stdout_sha256']);check(prior['query_count']==n and prior['window_count']==len(ws) and len(prior['masks'])==nm)
 sl,sr=setup(li),setup(ri);rows=grid(base,set(sl[4])|set(sr[4])|{v for z in ws for v in z[:2]})
 membership=[sum(1<<i for i,w in enumerate(ws) if contains(w,x)) for _,_,x in rows];a=classes(rows,sl);b=classes(rows,sr)
 def verify(p,fl):
  check(p['geometry']==stats(rows,fl) and len(p['queries'])==n)
  for j,(x,y) in enumerate(mapping):
   check(p['queries'][j]==dict(query_ordinal=j,**compare(rows,fl,a,b,x,y)))
  check(p['all_nominated']==compare(rows,fl,a,b,n,n))
 for j,p in enumerate(prior['masks']):
  check(p['mask']==j and p['window_count']==j.bit_count());verify(p,[m==j for m in membership])
 verify(prior['global'],[True]*len(rows))
 reqs=[]
 for m in masks:
  fl=[v==m for v in membership]
  for v in queries:
   x,y=(n,n) if v=='all_nominated' else mapping[v]
   reqs.append(dict(mask=m,query=v,**grade(rows,fl,a,b,x,y,policy)))
 statuses=[v['status'] for v in reqs];status='fail' if 'fail' in statuses else 'withheld' if 'withheld' in statuses else 'pass_available_only' if 'pass_available_only' in statuses else 'pass'
 return dict(schema='pocket.lattice.l18.common_support_continuity_contract.v1',input_sha256=sha(canon(q)),comparison_request_sha256=sha(canon(c)),comparison_stdout_sha256=q['comparison_stdout_sha256'],requirements=reqs,contract_status=status,scope='Exact declared mathematical support continuity tolerances within supplied mask regions and separately available hulls. No raw coordinates, actual measurement, quality, ranking, selection or inferred equivalence.',actual_measurement_verified=False,actual_quality_verified=False,source_truth_verified=False,source_ranking_performed=False,coordinate_selected=False,group_equivalence_inferred=False)
def main():
 try:
  check(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_IN+1);check(len(raw)<=MAX_IN)
  q=json.loads(raw.decode('utf-8','strict'),object_pairs_hook=unique,parse_int=integer,parse_float=no,parse_constant=no);check(len(canon(q))<=MAX_IN)
  out=canon(audit(q))+b'\n';check(len(out)<=MAX_OUT);sys.stdout.buffer.write(out);return 0
 except PinError:print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
 except (ValueError,TypeError,KeyError,IndexError,UnicodeError,OverflowError,RecursionError,OSError,subprocess.SubprocessError):print('{"error":"INVALID_CONTINUITY_CONTRACT"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
