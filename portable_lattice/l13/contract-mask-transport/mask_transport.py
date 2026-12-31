"""Exact sparse same-physical-row cross-contract named-mask transport."""
from collections import Counter
import hashlib,json,sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ("portable_lattice/l13/contract-evolution/contract_evolution.py",10640,"97b949f865f3160d3ff4ec8741ca64f808627737a506b8a43a25a3919464cd91"),
 ("portable_lattice/l13/contract-diagnosis/contract_diagnosis.py",12191,"9716d70c2636791d3e12e4a89dd85ddf623ee71ed8323cbab464cd7d333c2ebb"),
 ("portable_lattice/l13/contract-check/contract_check.py",10471,"a5f3ddb6e48e304dd810768224b2ae63f2fd4e50c59919be000bc12481683398"),
 ("portable_lattice/l01/schema_drift.py",6188,"ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9"),
 ("portable_lattice/l06/missingness.py",6459,"ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7"),
 ("portable_lattice/l16/quarantine.py",4694,"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"),
)
MAX_WIRE=4*1024*1024
MAX_OUTPUT=4*1024*1024
MAX_CELLS=1000
SIDES=("old","new")
def require(ok):
 if not ok:raise ValueError("invalid_contract_mask_transport")
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def _pins():
 checked=[]
 for rel,n,digest in PINS:
  p=ROOT/rel;require(not p.is_symlink())
  with p.open("rb") as f:b=f.read(n+1)
  require(len(b)==n and hashlib.sha256(b).hexdigest()==digest)
  checked.append((p,b))
 return checked
def _load():
 checked=_pins()
 # Both reviewed wrappers intentionally refuse reuse of the same three
 # literal A-private module names. B keeps strong references to its exact
 # compiled modules. Release only those newly created entries after identity
 # checking, before compiling C independently; never replace caller modules.
 names=("_lattice_l13_l01_reviewed","_lattice_l13_l06_reviewed","_lattice_l13_l16_reviewed")
 require(all(n not in sys.modules for n in names))
 p,b=checked[0];bm=ModuleType("_lattice_l13_v3_d_reviewed_B");bm.__file__=str(p)
 exec(compile(b,str(p),"exec",dont_inherit=True),bm.__dict__)
 for name,module in zip(names,(bm.A.l01,bm.A.l06,bm.A.l16)):
  require(sys.modules.get(name) is module);del sys.modules[name]
 p,b=checked[1];cm=ModuleType("_lattice_l13_v3_d_reviewed_C");cm.__file__=str(p)
 exec(compile(b,str(p),"exec",dont_inherit=True),cm.__dict__)
 return bm,cm
try:B,C=_load()
except (ValueError,OSError,ImportError,SyntaxError):
 if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
 raise
def _triple(rule):return tuple(rule[k] for k in ("field","reason","observed_kind"))
def _row_label(old,new):
 return "both_conform" if old and new else "gained_conformity" if new else "lost_conformity" if old else "both_invalid"
def audit(req):
 _pins();exact(req,("evolution","evolution_sha256","rules","diagnosis_sha256"))
 exact(req["rules"],SIDES);exact(req["diagnosis_sha256"],SIDES)
 require(len(C.canon(req))<=MAX_WIRE)
 require(C.A.is_digest(req["evolution_sha256"]) and all(C.A.is_digest(req["diagnosis_sha256"][s]) for s in SIDES))
 ep=req["evolution"];ev=B.audit(ep);require(C.sha(ev)==req["evolution_sha256"])
 require(ev["contract_digests"]["old"]!=ev["contract_digests"]["new"])
 common={k:ep[k] for k in ("source_base64","source_sha256","accepted_sha256")}
 reports={};rules={};contracts={};declarations={};bits={}
 for side in SIDES:
  contracts[side]=ep[side+"_contract"];declarations[side]=C.A._contracts(contracts[side])
  c=C.audit(dict(common,contract=contracts[side],receipt_sha256=ep["receipt_sha256"][side],rules=req["rules"][side]))
  require(C.sha(c)==req["diagnosis_sha256"][side])
  require(c["source_sha256"]==ev["source_sha256"] and c["accepted_sha256"]==ev["accepted_sha256"] and c["receipt_sha256"]==ev["receipt_sha256"][side])
  require(c["contract_sha256"]==ev["contract_digests"][side])
  require(all(c["counts"][k]==ev["counts"][k] for k in ("lines","accepted_rows","rejected_lines")))
  require(c["quarantine_reasons"]==ev["quarantine_reasons"] and c["quarantine_witnesses"]==ev["quarantine_witnesses"] and c["quarantine_witnesses_omitted"]==ev["quarantine_witnesses_omitted"])
  reports[side]=c;rules[side]=c["rule_order"];bits[side]={_triple(r):1<<i for i,r in enumerate(rules[side])}
 names={s:{r["name"]:_triple(r) for r in rules[s]} for s in SIDES}
 shared=sorted(names["old"].keys()&names["new"].keys())
 require(all(names["old"][n]==names["new"][n] for n in shared))
 raw=C.A._b64(common["source_base64"]);q=C.A.l16.quarantine(raw);accepted=q["accepted"];rejected=q["rejected"]
 require(q["input_sha256"]==ev["source_sha256"]==C.rawsha(raw) and C.sha(accepted)==ev["accepted_sha256"])
 require(len(accepted)==ev["counts"]["accepted_rows"] and len(rejected)==ev["counts"]["rejected_lines"])
 require(sorted(r["line"] for r in accepted+rejected)==list(range(1,q["counts"]["lines"]+1)))
 cells={};trans=Counter();events=Counter();changed=0
 for a in accepted:
  states={};issues={}
  for side in SIDES:
   decl,unknown=declarations[side];i=C._issues(a["record"],decl,unknown)
   require(i==B._issues(a["record"],contracts[side]))
   issues[side]=i;b=bits[side];mask=sum(b[p] for p in i if p in b);other=len(i-b.keys())
   states[side]=(mask,other)
  om,oo=states["old"];nm,no=states["new"];key=(om,bool(oo),nm,bool(no))
  old,new=issues["old"],issues["new"]
  label=_row_label(not old,not new);trans[label]+=1;changed+=old!=new
  events.update(dict(old=len(old),new=len(new),persisted=len(old&new),resolved=len(old-new),introduced=len(new-old)))
  if key not in cells:
   require(len(cells)<MAX_CELLS)
   cells[key]=dict(old_mask=om,old_has_other_violations=bool(oo),new_mask=nm,new_has_other_violations=bool(no),accepted_rows=0,old_named_occurrences=0,old_other_occurrences=0,new_named_occurrences=0,new_other_occurrences=0,first_witness=dict(line=a["line"],line_sha256=a["sha256"]),row_transition=label)
  c=cells[key];require(c["row_transition"]==label)
  c["accepted_rows"]+=1;c["old_named_occurrences"]+=om.bit_count();c["new_named_occurrences"]+=nm.bit_count();c["old_other_occurrences"]+=oo;c["new_other_occurrences"]+=no
 require({k:trans[k] for k in B.TRANS}==ev["row_transitions"] and changed==ev["changed_violation_rows"])
 require({k:events[k] for k in ("old","new","persisted","resolved","introduced")}==ev["violation_totals"])
 require(sum(c["accepted_rows"] for c in cells.values())==len(accepted))
 # Project sparse joint transport to every actual C class, including zeros.
 for side in SIDES:
  marg={}
  for c in cells.values():
   key=(c[side+"_mask"],c[side+"_has_other_violations"])
   a=marg.setdefault(key,[0,0,0,None])
   a[0]+=c["accepted_rows"];a[1]+=c[side+"_named_occurrences"];a[2]+=c[side+"_other_occurrences"]
   first=c["first_witness"]
   if a[3] is None or first["line"]<a[3]["line"]:a[3]=first
  actual={}
  for c in reports[side]["exact_classes"]:
   key=(c["mask"],c["has_other_violations"])
   actual[key]=[c["accepted_rows"],c["named_violation_occurrences"],c["other_violation_occurrences"],c["first_witness"]]
  require(set(marg)<=set(actual) and all(marg.get(k,[0,0,0,None])==v for k,v in actual.items()))
  require(sum(x[1]+x[2] for x in marg.values())==ev["violation_totals"][side])
 result=dict(schema="pocket.lattice.l13.contract_mask_transport.v1",
  scope="Exact occupied same-physical-row cross-contract named-mask/residual transport; no inferred schema, repair or source truth.",
  input_sha256=C.sha(req),evolution_sha256=req["evolution_sha256"],diagnosis_sha256=req["diagnosis_sha256"],
  source_sha256=ev["source_sha256"],accepted_sha256=ev["accepted_sha256"],receipt_sha256=ev["receipt_sha256"],contract_digests=ev["contract_digests"],
  rules=rules,shared_rule_names=shared,counts=ev["counts"],row_transitions=ev["row_transitions"],
  violation_totals=ev["violation_totals"],changed_violation_rows=changed,
  occupied_cell_count=len(cells),occupied_cells=[cells[k] for k in sorted(cells)],
  all_other_possible_cells_zero=True,quarantine_reasons=ev["quarantine_reasons"],
  quarantine_witnesses=ev["quarantine_witnesses"],quarantine_witnesses_omitted=ev["quarantine_witnesses_omitted"],
  raw_payload_disclosed=False,actual_migration_performed=False,repair_performed=False,source_truth_verified=False)
 require(len(C.canon(result))<=MAX_OUTPUT);return result
def main():
 try:
  require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_WIRE+1);require(len(raw)<=MAX_WIRE)
  p=C.A.l01;req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=p._object,parse_int=p._integer,parse_float=p._real,parse_constant=p._constant)
  sys.stdout.buffer.write(C.canon(audit(req))+b"\n");return 0
 except (ValueError,UnicodeError,TypeError,KeyError,OverflowError,RecursionError,OSError):
  print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
