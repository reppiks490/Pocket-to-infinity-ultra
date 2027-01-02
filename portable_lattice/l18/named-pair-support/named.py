"""Exact named declared pair conjunction support, never source selection."""
from fractions import Fraction
from collections import Counter
import hashlib,json,sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ("portable_lattice/l18/paired-group-survival/paired_group_survival.py",7399,"62377ee4b48fb201fa0b76c5056b8ce1ae7c9aeafdc588832c3839aa942fa9a1"),
 ("portable_lattice/l18/version-frontier-delta/version_frontier_delta.py",11656,"29f65e0dd41bb24b90b3bbb640c37a6c62d90d807a901fcb1cd69a4853488df1"),
 ("portable_lattice/l18/dependence-frontier/group_frontier.py",9554,"812e6965acbd8d3c5e13be35b93078dfc79f892c05a2c51983bc0bf26dab1e57"),
 ("portable_lattice/l18/frontier/frontier.py",5828,"12459756e223d8971ee047c888820ee762b8168b49bf43a1d6e213b51668d6c0"),
 ("portable_lattice/l18/intervals/bounds_audit.py",6536,"2d2b5c13d83fc82d2ff1873639a2c9ed9ee9f6c1decb132b9fb154911e3e1cf8"),
 ("portable_lattice/l18/reconcile.py",5846,"d8cf3106af25f4ac0679811b8f1dc6e27e1823c78f5030e81cb1f6d5439886c8"),
)
MAX_BYTES=4*1024*1024
MAX_QUERIES=8
MAX_PAIRS_PER_QUERY=8
def require(ok):
 if not ok:raise ValueError("invalid_named_pair_support")
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def _pins():
 checked=[]
 for rel,n,h in PINS:
  p=ROOT/rel;require(not p.is_symlink())
  with p.open("rb") as f:b=f.read(n+1)
  require(len(b)==n and hashlib.sha256(b).hexdigest()==h);checked.append((p,b))
 return checked
def _load():
 p,b=_pins()[0];m=ModuleType("_lattice_l18_v3_h_reviewed_F");m.__file__=str(p)
 exec(compile(b,str(p),"exec",dont_inherit=True),m.__dict__);return m
try:F=_load()
except (ValueError,OSError,ImportError,SyntaxError):
 if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
 raise
R=F.E.C._RECONCILE
def _totals(atoms):
 return dict(point_atoms=sum(a["kind"]=="point" for a in atoms),open_span_atoms=sum(a["kind"]=="open_span" for a in atoms),
  coordinate_width=str(sum((a["upper"]-a["lower"] for a in atoms),Fraction())))
def _regions(atoms,accept):
 out=[];cur=None
 for a in atoms:
  if accept(a):
   closed=a["kind"]=="point"
   if cur is None:cur=dict(lower=str(a["lower"]),upper=str(a["upper"]),lower_closed=closed,upper_closed=closed)
   else:
    require(cur["upper"]==str(a["lower"]));cur["upper"]=str(a["upper"]);cur["upper_closed"]=closed
  elif cur is not None:out.append(cur);cur=None
 if cur is not None:out.append(cur)
 return out
def _profile(atoms,accept,closed_required=False):
 selected=[a for a in atoms if accept(a)];t=_totals(selected);regions=_regions(atoms,accept)
 require(sum(Fraction(r["upper"])-Fraction(r["lower"]) for r in regions)==Fraction(t["coordinate_width"]))
 require(all(Fraction(r["lower"])<Fraction(r["upper"]) or r["lower_closed"] and r["upper_closed"] for r in regions))
 if closed_required:require(all(r["lower_closed"] and r["upper_closed"] for r in regions))
 return dict(**t,regions=regions,singleton_count=sum(r["lower"]==r["upper"] for r in regions))
def audit(req):
 _pins();exact(req,("paired","paired_sha256","queries"));require(len(F.canon(req))<=MAX_BYTES)
 dig=req["paired_sha256"];require(type(dig) is str and len(dig)==64 and all(c in "0123456789abcdef" for c in dig))
 f=req["paired"];report=F.audit(f);require(F.sha(report)==dig)
 pairs=[(z["old_group_id"],z["new_group_id"]) for z in report["group_pairs"]];require(pairs==sorted(pairs))
 index={p:i for i,p in enumerate(pairs)}
 raw=req["queries"];require(type(raw) is list and 1<=len(raw)<=MAX_QUERIES)
 names=set();sets=set();queries=[]
 for q in raw:
  exact(q,("name","pairs"));name=R._label(q["name"]);require(name not in names)
  pp=q["pairs"];require(type(pp) is list and 1<=len(pp)<=MAX_PAIRS_PER_QUERY)
  inds=[]
  for p in pp:
   exact(p,("old_group_id","new_group_id"));a,b=p["old_group_id"],p["new_group_id"]
   require(type(a) is str and type(b) is str and (a,b) in index);inds.append(index[a,b])
  require(len(set(inds))==len(inds));key=tuple(sorted(inds));require(key not in sets)
  names.add(name);sets.add(key);queries.append((name,key))
 queries.sort()
 old,new=[F.rows(f["version_request"][s]) for s in ("old","new")]
 mo={a for a,b in pairs};mn={b for a,b in pairs};xs=sorted({x for _,a,b in old+new for x in (a,b)})
 geometry=[]
 for i,x in enumerate(xs):
  geometry.append(("point",x,x,x))
  if i+1<len(xs):y=xs[i+1];geometry.append(("open_span",x,y,(x+y)/2))
 require(len(geometry)==report["common_atom_count"]==len(report["atoms"])<=511)
 atoms=[]
 for (kind,l,h,x),orig in zip(geometry,report["atoms"]):
  require(orig["kind"]==kind and Fraction(orig["lower"])==l and Fraction(orig["upper"])==h and Fraction(orig["witness_coordinate"])==x)
  o={g for g,a,b in old if a<=x<=b};n={g for g,a,b in new if a<=x<=b}
  states=["both" if a in o and b in n else "old_only" if a in o else "new_only" if b in n else "neither" for a,b in pairs]
  c=Counter(states);require(states==orig["pair_states"] and {k:c[k] for k in F.STATUS}==orig["pair_counts"])
  require(len(o)==orig["old_group_support"] and len(n)==orig["new_group_support"] and len(o-mo)==orig["unmatched_old_active"] and len(n-mn)==orig["unmatched_new_active"])
  support={i for i,s in enumerate(states) if s=="both"}
  mask=sum(1<<i for i,(_,p) in enumerate(queries) if set(p)<=support)
  atoms.append(dict(kind=kind,lower=l,upper=h,mask=mask,paired_support=len(support)))
 total=_totals(atoms);require(Fraction(total["coordinate_width"])==xs[-1]-xs[0])
 patterns=[]
 for m in sorted({a["mask"] for a in atoms}):
  patterns.append(dict(mask=m,**_profile(atoms,lambda a:a["mask"]==m)))
 require(sum(x["point_atoms"] for x in patterns)==total["point_atoms"] and sum(x["open_span_atoms"] for x in patterns)==total["open_span_atoms"])
 require(sum(Fraction(x["coordinate_width"]) for x in patterns)==Fraction(total["coordinate_width"]))
 query_profiles=[]
 for i,(name,inds) in enumerate(queries):
  selected=_profile(atoms,lambda a:a["mask"]&(1<<i),True)
  require(sum(x["point_atoms"] for x in patterns if x["mask"]&(1<<i))==selected["point_atoms"] and sum(x["open_span_atoms"] for x in patterns if x["mask"]&(1<<i))==selected["open_span_atoms"])
  require(sum(Fraction(x["coordinate_width"]) for x in patterns if x["mask"]&(1<<i))==Fraction(selected["coordinate_width"]))
  query_profiles.append(dict(name=name,pair_indices=list(inds),**selected))
 all_mask=(1<<len(queries))-1;all_queries=_profile(atoms,lambda a:a["mask"]==all_mask,True)
 hist=[dict(paired_support=k,**_totals([a for a in atoms if a["paired_support"]==k])) for k in range(len(pairs)+1)]
 require(sum(x["point_atoms"] for x in hist)==total["point_atoms"] and sum(x["open_span_atoms"] for x in hist)==total["open_span_atoms"] and sum(Fraction(x["coordinate_width"]) for x in hist)==Fraction(total["coordinate_width"]))
 result=dict(schema="pocket.lattice.l18.named_pair_support.v1",
  scope="Explicit named conjunctions of caller nominated paired declared groups within supplied finite hull; mathematical support only, not source truth or group recommendation.",
  input_sha256=F.sha(req),paired_sha256=dig,version_receipt_sha256=report["version_receipt_sha256"],common_finite_hull=report["common_finite_hull"],
  paired_group_count=len(pairs),pair_axis_sha256=F.sha(report["group_pairs"]),query_bit_order=[name for name,_ in queries],query_count=len(queries),
  atom_count=len(atoms),totals=total,paired_cardinality_histogram=hist,occupied_masks=patterns,other_masks_zero=True,query_profiles=query_profiles,all_queries=all_queries,
  source_truth_verified=False,source_ranking_performed=False,group_equivalence_inferred=False,source_removal_performed=False)
 require(len(F.canon(result))+1<=MAX_BYTES);return result
def main():
 try:
  require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_BYTES+1);require(len(raw)<=MAX_BYTES)
  q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=R._unique,parse_int=R._number,parse_float=R._number,parse_constant=R._number)
  sys.stdout.buffer.write(F.canon(audit(q))+b"\n");return 0
 except (ValueError,TypeError,KeyError,RecursionError,OverflowError,OSError,UnicodeError):
  print('{"error":"INVALID_NAMED_PAIR_SUPPORT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
