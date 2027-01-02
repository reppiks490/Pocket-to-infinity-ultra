"""Fixed synthetic caller-nominated coordinate check; no coordinate selection."""
import hashlib,json,os,re,subprocess,sys,tempfile
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
H='portable_lattice/l18/named-pair-support/named.py'
I='portable_lattice/l18/named-query-coexistence/coexistence.py'
PINS=(
(H,8234,'ca88a545a8ea6966996c91d328a6ae14dc90875fdefef4da4de21a46706decb5'),
('portable_lattice/l18/paired-group-survival/paired_group_survival.py',7399,'62377ee4b48fb201fa0b76c5056b8ce1ae7c9aeafdc588832c3839aa942fa9a1'),
('portable_lattice/l18/version-frontier-delta/version_frontier_delta.py',11656,'29f65e0dd41bb24b90b3bbb640c37a6c62d90d807a901fcb1cd69a4853488df1'),
('portable_lattice/l18/dependence-frontier/group_frontier.py',9554,'812e6965acbd8d3c5e13be35b93078dfc79f892c05a2c51983bc0bf26dab1e57'),
('portable_lattice/l18/frontier/frontier.py',5828,'12459756e223d8971ee047c888820ee762b8168b49bf43a1d6e213b51668d6c0'),
('portable_lattice/l18/intervals/bounds_audit.py',6536,'2d2b5c13d83fc82d2ff1873639a2c9ed9ee9f6c1decb132b9fb154911e3e1cf8'),
('portable_lattice/l18/reconcile.py',5846,'d8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8'),
(I,8006,'372e5bcf3b2f5f0da2e4365ab12d7c25c12590665eef7b1b69de06ed93f7999a'))
MAX=4*1024*1024+2048
def need(x):
 if not x:raise ValueError()
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(p):
 d={}
 for k,v in p:need(k not in d);d[k]=v
 return d
def nope(_):raise ValueError()
def parse(b):return json.loads(b.decode('utf8','strict'),object_pairs_hook=unique,parse_int=nope,parse_float=nope,parse_constant=nope)
def hex64(x):need(type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None);return x
def decimal(x):
 need(type(x) is str and re.fullmatch(r'[+-]?[0-9]{1,32}(?:\.[0-9]{1,32})?',x) is not None);return Fraction(x)
def pins():
 out=[]
 for r,n,h in PINS:
  p=ROOT/r;need(not p.is_symlink())
  with p.open('rb') as f:b=f.read(n+1)
  need(len(b)==n and sha(b)==h);out.append((r,b))
 return out
def actual(i,pin):
 ir=canon(i);need(len(ir)<=4*1024*1024+1024);hr=canon(i['named_request']);need(len(hr)<=4*1024*1024);saved=pins()
 with tempfile.TemporaryDirectory(prefix='l18-candidate-') as t:
  t=Path(t)
  for r,b in saved:
   p=t/r;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
  def run(path,raw,cap):
   p=subprocess.run([sys.executable,'-I','-B',str(t/path)],input=raw,capture_output=True,cwd=t,env={'PATH':os.defpath,'LC_ALL':'C','TZ':'UTC'},timeout=90)
   need(p.returncode==0 and not p.stderr and len(p.stdout)<=cap);o=json.loads(p.stdout,object_pairs_hook=unique,parse_float=nope,parse_constant=nope);need(canon(o)+b'\n'==p.stdout);return o,p.stdout
  a,ao=run(I,ir,1024*1024);b,bo=run(H,hr,4*1024*1024)
 need(hex64(pin)==sha(ao) and hex64(i['named_receipt_sha256'])==sha(bo[:-1]) and a['input_sha256']==sha(ir) and b['input_sha256']==sha(hr) and a['named_receipt_sha256']==i['named_receipt_sha256'])
 need(a['schema']=='pocket.lattice.l18.named_query_coexistence.v1' and b['schema']=='pocket.lattice.l18.named_pair_support.v1')
 return a,b
def includes(r,x):
 a,b=Fraction(r['lower']),Fraction(r['upper']);need(type(r['lower_closed']) is bool and type(r['upper_closed']) is bool)
 return (a<x or a==x and r['lower_closed']) and (x<b or x==b and r['upper_closed'])
def model(side):
 groups={v['source_id']:v['dependence_group_id'] for v in side['source_groups']}
 return [(groups[r['source_id']],decimal(r['lower']),decimal(r['upper'])) for r in side['claims']]
def gate(q):
 need(type(q) is dict and set(q)=={'coexistence_request','coexistence_stdout_sha256','candidate'} and len(canon(q))<=MAX)
 x=decimal(q['candidate']);i=q['coexistence_request'];a,h=actual(i,q['coexistence_stdout_sha256'])
 names=sorted(i['query_names']);orders=h['query_bit_order'];need(names==a['query_bit_order'] and 2<=len(names)<=8)
 named=i['named_request'];f=named['paired'];pairs=[(p['old_group_id'],p['new_group_id']) for p in f['group_pairs']];need(len(pairs)==h['paired_group_count']<=64)
 queries={v['name']:{(p['old_group_id'],p['new_group_id']) for p in v['pairs']} for v in named['queries']};need(sorted(queries)==orders and all(k in queries for k in names))
 old,new=[model(f['version_request'][s]['frontier_request']) for s in ('old','new')]
 xs=sorted({v for _,l,u in old+new for v in (l,u)});need(xs and 2*len(xs)-1==h['atom_count']==a['atom_count']<=511)
 hull=h['common_finite_hull'];need(Fraction(hull['lower'])==xs[0] and Fraction(hull['upper'])==xs[-1])
 def at(v):
  o={g for g,l,u in old if l<=v<=u};n={g for g,l,u in new if l<=v<=u}
  present={(l,r) for l,r in pairs if l in o and r in n}
  ok={k for k,ps in queries.items() if ps<=present}
  return len(present),ok
 grid=xs+[(l+r)/2 for l,r in zip(xs,xs[1:])];global_ok=any(set(names)<=at(v)[1] for v in grid)
 full=(1<<len(names))-1
 need(global_ok==any(r['mask']==full for r in a['maximal_coexistent']) and global_ok==(not any((m&full)==m for m in a['minimal_noncoexistent_masks'])))
 inside=xs[0]<=x<=xs[-1];paired=checked=qualified=None;at_endpoint=None
 if inside:
  paired,ok=at(x);mask=sum(1<<j for j,k in enumerate(orders) if k in ok)
  hit=[r['mask'] for r in h['occupied_masks'] if any(includes(v,x) for v in r['regions'])];need(hit==[mask])
  profiles={p['name']:p for p in h['query_profiles']};need(set(profiles)==set(orders))
  need(all((k in ok)==any(includes(r,x) for r in profiles[k]['regions']) for k in orders))
  checked=sum(k in ok for k in names);qualified=checked==len(names);need(not qualified or global_ok);at_endpoint=x in xs
 return dict(schema='pocket.lattice.l18.named_candidate_check.v1',nominated_query_count=len(names),global_coexistence=global_ok,inside_supplied_hull=inside,candidate_is_declared_endpoint=at_endpoint,paired_support_count=paired,candidate_supported_query_count=checked,candidate_all_nominated_supported=qualified,source_truth_verified=False,source_ranking_performed=False,coordinate_selected=False,group_equivalence_inferred=False)
def main():
 try:
  need(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX+1);need(len(raw)<=MAX)
  out=canon(gate(parse(raw)))+b'\n';need(len(out)<=4096);sys.stdout.buffer.write(out);return 0
 except (ValueError,TypeError,KeyError,IndexError,OverflowError,RecursionError,OSError,subprocess.SubprocessError,ZeroDivisionError):
  print('{"error":"INVALID_NAMED_CANDIDATE"}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
