"""Exact bounded named query coexistence, mathematical certificates only."""
from fractions import Fraction
from collections import Counter
import hashlib,json,sys,math
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l18/named-pair-support/named.py",8234,"ca88a545a8ea6966996c91d328a6ae14dc90875fdefef4da4de21a46706decb5"),
("portable_lattice/l18/paired-group-survival/paired_group_survival.py",7399,"62377ee4b48fb201fa0b76c5056b8ce1ae7c9aeafdc588832c3839aa942fa9a1"),
("portable_lattice/l18/version-frontier-delta/version_frontier_delta.py",11656,"29f65e0dd41bb24b90b3bbb640c37a6c62d90d807a901fcb1cd69a4853488df1"),
("portable_lattice/l18/dependence-frontier/group_frontier.py",9554,"812e6965acbd8d3c5e13be35b93078dfc79f892c05a2c51983bc0bf26dab1e57"),
("portable_lattice/l18/frontier/frontier.py",5828,"12459756e223d8971ee047c888820ee762b8168b49bf43a1d6e213b51668d6c0"),
("portable_lattice/l18/intervals/bounds_audit.py",6536,"2d2b5c13d83fc82d2ff1873639a2c9ed9ee9f6c1decb132b9fb154911e3e1cf8"),
("portable_lattice/l18/reconcile.py",5846,"d8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8"))
MAX_INPUT=4*1024*1024+1024
MAX_OUTPUT=1024*1024
def require(x):
 if not x:raise ValueError("INVALID_NAMED_QUERY_COEXISTENCE")
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(v):return hashlib.sha256(canon(v)).hexdigest()
def pins():
 out=[]
 for rel,n,h in PINS:
  p=ROOT/rel;require(not p.is_symlink())
  with p.open("rb") as f:b=f.read(n+1)
  require(len(b)==n and hashlib.sha256(b).hexdigest()==h);out.append((p,b))
 return out
try:
 p,b=pins()[0];H=ModuleType("_l18_reviewed_H");H.__file__=str(p)
 exec(compile(b,str(p),"exec",dont_inherit=True),H.__dict__)
except (ValueError,ImportError,OSError,SyntaxError):
 if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
 raise
def exact(x,k):require(type(x) is dict and set(x)==set(k))
def context(q):
 group={r["source_id"]:r["dependence_group_id"] for r in q["source_groups"]}
 return [(group[r["source_id"]],Fraction(r["lower"]),Fraction(r["upper"])) for r in q["claims"]]
def profile(atoms,pred):
 pts=spans=0;width=Fraction(0);regions=[];prev=False
 for kind,a,b,mask,_ in atoms:
  if not pred(mask):prev=False;continue
  point=kind=="point";pts+=point;spans+=not point;width+=b-a
  if prev:
   require(regions[-1]["upper"]==str(a));regions[-1]["upper"]=str(b);regions[-1]["upper_closed"]=point
  else:regions.append(dict(lower=str(a),upper=str(b),lower_closed=point,upper_closed=point))
  prev=True
 return dict(point_atoms=pts,open_span_atoms=spans,coordinate_width=str(width),regions=regions,singleton_count=sum(r["lower"]==r["upper"] for r in regions))
def audit(req):
 pins();exact(req,("named_request","named_receipt_sha256","query_names"));require(len(canon(req))<=MAX_INPUT)
 q=req["named_request"];h=H.audit(q);require(sha(h)==req["named_receipt_sha256"] and h["input_sha256"]==sha(q) and h["schema"]=="pocket.lattice.l18.named_pair_support.v1")
 raw=req["query_names"];require(type(raw) is list and 2<=len(raw)<=8 and all(type(x) is str for x in raw) and len(set(raw))==len(raw))
 names=sorted(raw);qmap={x["name"]:x["pairs"] for x in q["queries"]};ordered=sorted(qmap)
 require(ordered==h["query_bit_order"] and all(n in ordered for n in names))
 f=q["paired"];pairs=sorted((p["old_group_id"],p["new_group_id"]) for p in f["group_pairs"])
 axis=[dict(old_group_id=a,new_group_id=b) for a,b in pairs];require(sha(axis)==h["pair_axis_sha256"])
 old,new=[context(f["version_request"][s]["frontier_request"]) for s in ("old","new")]
 xs=sorted({x for _,a,b in old+new for x in (a,b)});geometry=[]
 for i,x in enumerate(xs):
  geometry.append(("point",x,x,x))
  if i+1<len(xs):y=xs[i+1];geometry.append(("open_span",x,y,(x+y)/2))
 require(len(geometry)==h["atom_count"]<=511)
 atoms=[]
 for kind,a,b,x in geometry:
  o={g for g,l,u in old if l<=x<=u};n={g for g,l,u in new if l<=x<=u}
  support={(l,r) for l,r in pairs if l in o and r in n}
  mask=sum(1<<i for i,k in enumerate(ordered) if all((p["old_group_id"],p["new_group_id"]) in support for p in qmap[k]))
  atoms.append((kind,a,b,mask,len(support)))
 # Reconstruct all actual H mask geometry, not just queried subset.
 observed=[dict(mask=m,**profile(atoms,lambda z:z==m)) for m in sorted({a[3] for a in atoms})]
 require(observed==h["occupied_masks"])
 original=[]
 for i,k in enumerate(ordered):
  inds=sorted(pairs.index((p["old_group_id"],p["new_group_id"])) for p in qmap[k])
  original.append(dict(name=k,pair_indices=inds,**profile(atoms,lambda z:z&(1<<i))))
 require(original==h["query_profiles"] and profile(atoms,lambda z:z==(1<<len(ordered))-1)==h["all_queries"])
 total=profile(atoms,lambda z:True);require({k:total[k] for k in ("point_atoms","open_span_atoms","coordinate_width")}==h["totals"])
 # Actual paired cardinalities checked independently even for unqueried pairs.
 hist=[]
 for n in range(len(pairs)+1):
  sub=[a for a in atoms if a[4]==n];hist.append(dict(paired_support=n,point_atoms=sum(a[0]=="point" for a in sub),open_span_atoms=sum(a[0]=="open_span" for a in sub),coordinate_width=str(sum((a[2]-a[1] for a in sub),Fraction()))))
 require(hist==h["paired_cardinality_histogram"])
 reduced=[(kind,a,b,sum(1<<j for j,k in enumerate(names) if m&(1<<ordered.index(k))),n) for kind,a,b,m,n in atoms]
 allmask=(1<<len(names))-1
 supports={}
 for m in range(allmask+1):
  supports[m]=profile(reduced,lambda z:(z&m)==m)
  require(all(r["lower_closed"] and r["upper_closed"] for r in supports[m]["regions"]))
 feasible={m for m,p in supports.items() if p["regions"]}
 require(0 in feasible)
 minimal=[m for m in range(1,allmask+1) if m not in feasible and all((m^(1<<i)) in feasible for i in range(len(names)) if m&(1<<i))]
 maximal=[m for m in sorted(feasible) if all((m|(1<<i)) not in feasible for i in range(len(names)) if not m&(1<<i))]
 # Every infeasible set contains a minimal noncoexistent subset and
 # every feasible set is contained in a maximal coexistent subset.
 require(all(any((m&z)==z for z in minimal) for m in supports if m not in feasible))
 require(all(any((m&z)==m for z in maximal) for m in feasible))
 hist=[]
 for k in range(len(names)+1):
  f=sum(m.bit_count()==k for m in feasible);n=math.comb(len(names),k)-f
  require(n>=0);hist.append(dict(query_count=k,coexistent_count=f,noncoexistent_count=n))
 out=dict(schema="pocket.lattice.l18.named_query_coexistence.v1",scope="Mathematical coexistence of explicitly nominated named query subsets on supplied finite hull; no query or source recommendation.",
  input_sha256=sha(req),named_receipt_sha256=req["named_receipt_sha256"],query_bit_order=names,atom_count=len(atoms),evaluated_subset_count=len(supports),coexistent_subset_count=len(feasible),noncoexistent_subset_count=len(supports)-len(feasible),empty_subset_is_logical_neutral=True,cardinality_histogram=hist,
  minimal_noncoexistent_masks=minimal,maximal_coexistent=[dict(mask=m,witness_region=supports[m]["regions"][0],component_count=len(supports[m]["regions"]),coordinate_width=supports[m]["coordinate_width"],singleton_count=supports[m]["singleton_count"]) for m in maximal],
  source_truth_verified=False,source_ranking_performed=False,group_equivalence_inferred=False,source_removal_performed=False,query_selected=False)
 require(len(canon(out))+1<=MAX_OUTPUT);return out
def main():
 try:
  require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
  q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=H.R._unique,parse_int=H.R._number,parse_float=H.R._number,parse_constant=H.R._number)
  sys.stdout.buffer.write(canon(audit(q))+b"\n");return 0
 except (ValueError,TypeError,KeyError,IndexError,RecursionError,OverflowError,OSError,UnicodeError):
  print('{"error":"INVALID_NAMED_QUERY_COEXISTENCE"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
