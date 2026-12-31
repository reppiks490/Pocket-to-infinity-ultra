"""Exact finite-window profiles of supplied paired group support."""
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
MAX_WINDOWS=8
MAX_THRESHOLDS=8
MAX_ATOMS=513
def require(ok):
 if not ok:raise ValueError("invalid_windowed_paired_profile")
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def _pins():
 saved=[]
 for rel,n,h in PINS:
  p=ROOT/rel;require(not p.is_symlink())
  with p.open("rb") as f:b=f.read(n+1)
  require(len(b)==n and hashlib.sha256(b).hexdigest()==h);saved.append((p,b))
 return saved
def _load():
 p,b=_pins()[0];m=ModuleType("_lattice_l18_v3_g_reviewed_F");m.__file__=str(p)
 exec(compile(b,str(p),"exec",dont_inherit=True),m.__dict__);return m
try:F=_load()
except (ValueError,OSError,ImportError,SyntaxError):
 if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
 raise
R=F.E.C._RECONCILE
def _totals(atoms):
 return dict(point_atoms=sum(a["kind"]=="point" for a in atoms),open_span_atoms=sum(a["kind"]=="open_span" for a in atoms),
  coordinate_width=str(sum((Fraction(a["upper"])-Fraction(a["lower"]) for a in atoms),Fraction())))
def _regions(atoms,k):
 out=[];cur=None
 for a in atoms:
  if a["paired_support"]>=k:
   closed=a["kind"]=="point"
   if cur is None:cur=dict(lower=a["lower"],upper=a["upper"],lower_closed=closed,upper_closed=closed)
   else:
    require(cur["upper"]==a["lower"]);cur["upper"]=a["upper"];cur["upper_closed"]=closed
  elif cur is not None:out.append(cur);cur=None
 if cur is not None:out.append(cur)
 return out
def _origin(geometry,origins):
 kind,l,h,x=geometry
 # A newly introduced closed cut point may lie in an original open span;
 # direct pair membership must equal that unique containing original cell.
 matches=[]
 for a,b,o in origins:
  if a==b:
   if kind=="point" and x==a:matches.append(o)
  elif a<x<b and a<=l<=h<=b:matches.append(o)
 require(len(matches)==1);return matches[0]
def _window(w,origin_points,origins,old,new,pairs,thresholds,hull):
 exact(w,("label","lower","upper","lower_closed","upper_closed"))
 name=R._label(w["label"]);lo=Fraction(R._decimal(w["lower"]));hi=Fraction(R._decimal(w["upper"]))
 lc=w["lower_closed"];uc=w["upper_closed"];require(type(lc) is bool and type(uc) is bool and hull[0]<=lo<=hi<=hull[1] and (lo<hi or lc and uc))
 points=sorted({lo,hi}|{x for x in origin_points if lo<=x<=hi});geometries=[]
 for i,x in enumerate(points):
  if (x!=lo or lc) and (x!=hi or uc):geometries.append(("point",x,x,x))
  if i+1<len(points):
   y=points[i+1];geometries.append(("open_span",x,y,(x+y)/2))
 require(1<=len(geometries)<=MAX_ATOMS)
 atoms=[];mo={a for a,b in pairs};mn={b for a,b in pairs}
 for g in geometries:
  kind,l,h,x=g;origin=_origin(g,origins)
  o={group for group,a,b in old if a<=x<=b};n={group for group,a,b in new if a<=x<=b}
  states=["both" if a in o and b in n else "old_only" if a in o else "new_only" if b in n else "neither" for a,b in pairs]
  counts=Counter(states)
  require(states==origin["pair_states"] and {k:counts[k] for k in F.STATUS}==origin["pair_counts"])
  require(len(o)==origin["old_group_support"] and len(n)==origin["new_group_support"])
  require(len(o-mo)==origin["unmatched_old_active"] and len(n-mn)==origin["unmatched_new_active"])
  atoms.append(dict(kind=kind,lower=str(l),upper=str(h),paired_support=counts["both"]))
 totals=_totals(atoms);require(Fraction(totals["coordinate_width"])==hi-lo)
 histogram=[dict(paired_support=k,**_totals([a for a in atoms if a["paired_support"]==k])) for k in range(len(pairs)+1)]
 require(sum(x["point_atoms"] for x in histogram)==totals["point_atoms"] and sum(x["open_span_atoms"] for x in histogram)==totals["open_span_atoms"])
 require(sum(Fraction(x["coordinate_width"]) for x in histogram)==hi-lo)
 profiles=[]
 for k in thresholds:
  qualifying=[a for a in atoms if a["paired_support"]>=k];t=_totals(qualifying);regions=_regions(atoms,k)
  require(sum(Fraction(r["upper"])-Fraction(r["lower"]) for r in regions)==Fraction(t["coordinate_width"]))
  for r in regions:require(Fraction(r["lower"])<Fraction(r["upper"]) or r["lower_closed"] and r["upper_closed"])
  require(sum(x["point_atoms"] for x in histogram if x["paired_support"]>=k)==t["point_atoms"] and sum(x["open_span_atoms"] for x in histogram if x["paired_support"]>=k)==t["open_span_atoms"])
  require(sum(Fraction(x["coordinate_width"]) for x in histogram if x["paired_support"]>=k)==Fraction(t["coordinate_width"]))
  profiles.append(dict(target_k=k,regions=regions,singleton_count=sum(r["lower"]==r["upper"] for r in regions),**t))
 return dict(label=name,lower=str(lo),upper=str(hi),lower_closed=lc,upper_closed=uc,window_width=str(hi-lo),atom_count=len(atoms),max_paired_support=max(a["paired_support"] for a in atoms),
  totals=totals,histogram=histogram,thresholds=profiles)
def audit(req):
 _pins();exact(req,("paired","paired_sha256","windows","thresholds"));require(len(F.canon(req))<=MAX_BYTES)
 dig=req["paired_sha256"];require(type(dig) is str and len(dig)==64 and all(c in "0123456789abcdef" for c in dig))
 f=req["paired"];report=F.audit(f);require(F.sha(report)==dig)
 old,new=[F.rows(f["version_request"][s]) for s in ("old","new")]
 pairs=[(x["old_group_id"],x["new_group_id"]) for x in report["group_pairs"]];require(pairs==sorted(pairs))
 raw=req["thresholds"];require(type(raw) is list and 1<=len(raw)<=MAX_THRESHOLDS)
 thresholds=[]
 for x in raw:
  require(type(x) is str and x.isascii() and x.isdigit() and len(x)<=2 and str(int(x))==x and 1<=int(x)<=64);thresholds.append(int(x))
 require(len(set(thresholds))==len(thresholds))
 windows=req["windows"];require(type(windows) is list and 1<=len(windows)<=MAX_WINDOWS)
 orig=report["atoms"];require(len(orig)==report["common_atom_count"]<=511)
 origins=[(Fraction(a["lower"]),Fraction(a["upper"]),a) for a in orig];points={a for a,b,_ in origins if a==b}
 hull=(Fraction(report["common_finite_hull"]["lower"]),Fraction(report["common_finite_hull"]["upper"]))
 require(min(points)==hull[0] and max(points)==hull[1])
 results=[_window(w,points,origins,old,new,pairs,thresholds,hull) for w in windows]
 require(len(set(w["label"] for w in results))==len(results))
 result=dict(schema="pocket.lattice.l18.windowed_paired_profile.v1",
  scope="Independent caller coordinate windows clipped to supplied common finite hull; exact paired declared-group counts, not confidence/probability or source truth.",
 input_sha256=F.sha(req),paired_sha256=dig,version_receipt_sha256=report["version_receipt_sha256"],common_finite_hull=report["common_finite_hull"],
 paired_group_count=len(pairs),original_target_k=report["target_k"],window_count=len(results),thresholds=thresholds,windows=results,
 windows_pooled=False,source_truth_verified=False,source_ranking_performed=False,group_equivalence_inferred=False)
 require(len(F.canon(result))+1<=MAX_BYTES);return result
def main():
 try:
  require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_BYTES+1);require(len(raw)<=MAX_BYTES)
  q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=R._unique,parse_int=R._number,parse_float=R._number,parse_constant=R._number)
  sys.stdout.buffer.write(F.canon(audit(q))+b"\n");return 0
 except (ValueError,TypeError,KeyError,RecursionError,OverflowError,OSError,UnicodeError):
  print('{"error":"INVALID_WINDOWED_PAIRED_PROFILE"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
