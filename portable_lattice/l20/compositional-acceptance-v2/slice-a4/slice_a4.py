"""Two exact contract diagnoses to selective cross-root comparison."""
from collections import Counter
import hashlib,json,sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parent.parents[3]
PINS=(
 ("portable_lattice/l13/contract-diagnosis/contract_diagnosis.py",12191,"9716d70c2636791d3e12e4a89dd85ddf623ee71ed8323cbab464cd7d333c2ebb"),
 ("portable_lattice/l14/cross-root-comparison/cross_root_comparison.py",7450,"d989d0d545d8e1378a9051c41a9f134fae070d65492fabc256d00f4b9eb8b1b4"),
 ("portable_lattice/l13/contract-check/contract_check.py",10471,"a5f3ddb6e48e304dd810768224b2ae63f2fd4e50c59919be000bc12481683398"),
 ("portable_lattice/l01/schema_drift.py",6188,"ca63076b3b09a6a0e0fe85d10c600b98fdab8ab2a2e96d3d9003de3be02bd4a9"),
 ("portable_lattice/l06/missingness.py",6459,"ab767b1a0ea1605628f94c576a640d07e498dcffb30c07e2f020a4b934b936a7"),
 ("portable_lattice/l16/quarantine.py",4694,"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"),
 ("portable_lattice/l14/multi-range-proof/multi_range.py",7075,"95fa929a0c64867fbe11ec35fd4ad1eeb345ffd253e1c43c950b64c4ac267181"),
 ("portable_lattice/l14/range-proof/range_proof.py",9284,"aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114"),
 ("portable_lattice/l14/inert_table.py",6389,"fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a"),
)
MAX_INPUT=4*1024*1024
MAX_OUT=1024*1024
HEADERS=["physical_ordinal","line_sha256","named_mask","has_other_violations"]
def require(ok):
 if not ok:raise ValueError("invalid_a4")
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def _pins():
 checked=[]
 for rel,n,h in PINS:
  p=ROOT/rel;require(not p.is_symlink() and p.resolve()==p)
  with p.open("rb") as f:b=f.read(n+1)
  require(len(b)==n and hashlib.sha256(b).hexdigest()==h);checked.append((p,b))
 return checked
def _load():
 modules=[]
 for name,(p,b) in zip(("C","E"),_pins()[:2]):
  m=ModuleType("_lattice_l20_v3_a4_reviewed_"+name);m.__file__=str(p)
  exec(compile(b,str(p),"exec",dont_inherit=True),m.__dict__);modules.append(m)
 return modules
try:C,E=_load()
except (ValueError,OSError,ImportError,SyntaxError):
 if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
 raise
def _kind(v):return {type(None):"null",bool:"boolean",int:"integer",float:"real",str:"string"}[type(v)]
def _issues(row,contract):
 fields={x["name"]:x for x in contract["fields"]};out=set()
 for name,f in fields.items():
  if name not in row:
   if f["required"]:out.add((name,"missing_required","absent"))
  elif row[name] is None:
   if not f["nullable"]:out.add((name,"null_disallowed","null"))
  elif _kind(row[name]) not in f["types"]:out.add((name,"type_disallowed",_kind(row[name])))
 if contract["unknown_fields"]=="reject":out.update((k,"unknown_field",_kind(row[k])) for k in row.keys()-fields.keys())
 return out
def _ranges(ids):
 out=[]
 for i in ids:
  if out and out[-1]["end"]==i:out[-1]["end"]=i+1
  else:out.append(dict(start=i,end=i+1))
 require(len(out)<=16);return out
def _side(spec,rule_names):
 exact(spec,("diagnosis","diagnosis_sha256","expected_root","ranges"))
 require(C.A.is_digest(spec["diagnosis_sha256"]) and E.is_digest(spec["expected_root"]))
 q=spec["diagnosis"];rep=C.audit(q);require(C.sha(rep)==spec["diagnosis_sha256"])
 raw=C.A._b64(q["source_base64"]);cust=C.A.l16.quarantine(raw);accepted=cust["accepted"];rejected=cust["rejected"]
 require(cust["input_sha256"]==rep["source_sha256"]==q["source_sha256"]==C.rawsha(raw) and C.sha(accepted)==rep["accepted_sha256"]==q["accepted_sha256"])
 # Independent exact physical LF split; CRLF/final unterminated retain bytes.
 parts=raw.split(b"\n");lines=[p+b"\n" for p in parts[:-1]]+([parts[-1]] if parts[-1] else [])
 physical={i+1:C.rawsha(b) for i,b in enumerate(lines)}
 rows=accepted+rejected
 require(len(physical)==len(rows)==rep["counts"]["lines"] and {r["line"]:r["sha256"] for r in rows}==physical)
 require(len(accepted)==rep["counts"]["accepted_rows"] and len(rejected)==rep["counts"]["rejected_lines"] and [r["line"] for r in accepted]==sorted(r["line"] for r in accepted))
 rules=rep["rule_order"];names=[r["name"] for r in rules]
 require(all(n in names for n in rule_names))
 bits=sum(1<<names.index(n) for n in rule_names);pred=[tuple(r[k] for k in ("field","reason","observed_kind")) for r in rules]
 classes=Counter();residual=Counter();first={};table=[];ids=[]
 for i,a in enumerate(accepted):
  issues=_issues(a["record"],q["contract"]);mask=sum(1<<j for j,p in enumerate(pred) if p in issues);other=len(issues-set(pred))
  key=(mask,bool(other));classes[key]+=1;residual[key]+=other;first.setdefault(key,dict(line=a["line"],line_sha256=a["sha256"]))
  table.append([a["line"],a["sha256"],mask,bool(other)])
  if mask&bits==bits:ids.append(i)
 expected=[]
 for mask in range(1<<len(names)):
  match=[n for j,n in enumerate(names) if mask&(1<<j)]
  for r in (False,True):
   key=(mask,r);n=classes[key];expected.append(dict(mask=mask,matched_rules=match,has_other_violations=r,accepted_rows=n,named_violation_occurrences=n*len(match),other_violation_occurrences=residual[key],first_witness=first.get(key)))
 require(E.canon(expected)==E.canon(rep["exact_classes"]))
 sub=next(x for x in rep["subset_support"] if x["subset_mask"]==bits)
 require(sub["accepted_rows_containing_subset"]==len(ids) and sub["with_other_violations"]==sum(table[i][3] for i in ids) and sub["without_other_violations"]==sum(not table[i][3] for i in ids))
 rs=_ranges(ids);require(E.canon(rs)==E.canon(spec["ranges"]) and 1<=len(ids)<=128)
 b=E.B;a=b._dependency(check_disk=True);inert=a._dependency(check_disk=True)
 tt=dict(headers=HEADERS,rows=table);bundle=inert.encode(tt)
 require(E.canon(inert.decode(bundle["transport"],bundle["manifest"]))==E.canon(tt))
 root=a.commit(bundle);require(root["root_sha256"]==spec["expected_root"] and root["row_count"]==len(table) and root["columns"]==4)
 tokens=[s.split(",") for s in bundle["transport"][:-1].split("\n")];header=tokens[0];all_rows=tokens[1:]
 proof=b.prove(bundle,rs);selected=[all_rows[i] for i in ids];verification=b.verify(proof,spec["expected_root"],header,selected)
 require(verification["verified"] is True and verification["membership_rows"]==len(ids) and proof["ranges"]==rs and verification["root_sha256"]==spec["expected_root"])
 # E receives only selected tokens and proof, never whole table/bundle.
 payload=dict(request=dict(proof=proof,expected_root=spec["expected_root"],header_tokens=header,selected_rows=selected),receipt_sha256=E.digest(verification))
 result=dict(source_sha256=rep["source_sha256"],accepted_sha256=rep["accepted_sha256"],diagnosis_sha256=spec["diagnosis_sha256"],
  root_sha256=spec["expected_root"],commitment_sha256=E.digest(root),diagnostic_table_sha256=bundle["manifest"]["table_sha256"],diagnostic_transport_sha256=bundle["manifest"]["transport_sha256"],
  proof_sha256=E.digest(proof),proof_receipt_sha256=E.digest(verification),selected_ranges=rs,
  counts=dict(lines=len(lines),accepted=len(accepted),rejected=len(rejected),selected=len(ids)),
  selected_physical_ordinal_sha256=E.digest([table[i][0] for i in ids]),all_classes_reconciled=True)
 return result,payload,dict(zip(ids,[table[i] for i in ids])),rules
def audit(req):
 _pins();exact(req,("left","right","rule_names","pairs"))
 require(len(E.canon(req))<=MAX_INPUT)
 ns=req["rule_names"];require(type(ns) is list and 1<=len(ns)<=8 and all(type(n) is str for n in ns) and len(ns)==len(set(ns)))
 l,lp,lmap,lr=_side(req["left"],ns);r,rp,rmap,rr=_side(req["right"],ns)
 require(E.canon(lr)==E.canon(rr) and l["root_sha256"]!=r["root_sha256"] and len(lmap)==len(rmap))
 pairs=req["pairs"];require(type(pairs) is list and 1<=len(pairs)<=128 and len(pairs)==len(lmap)==len(rmap))
 ls=set();rs=set()
 for p in pairs:
  exact(p,("left_index","right_index"));a,b=p["left_index"],p["right_index"]
  require(type(a) is int and type(b) is int and a in lmap and b in rmap and a not in ls and b not in rs)
  ls.add(a);rs.add(b)
 require(ls==set(lmap) and rs==set(rmap))
 e_req=dict(left=lp,right=rp,pairs=pairs);require(len(E.canon(e_req))<=E.MAX_WIRE)
 compare=E.audit(e_req)
 require(compare["left_receipt_sha256"]==l["proof_receipt_sha256"] and compare["right_receipt_sha256"]==r["proof_receipt_sha256"])
 require(compare["left_root_sha256"]==l["root_sha256"] and compare["right_root_sha256"]==r["root_sha256"])
 require(compare["header_sha256"]==lp["request"]["proof"]["header_sha256"]==rp["request"]["proof"]["header_sha256"] and compare["columns"]==4)
 require(compare["left_original_row_count"]==l["counts"]["accepted"] and compare["right_original_row_count"]==r["counts"]["accepted"])
 require(len(compare["row_witnesses"])==len(pairs))
 lt=dict(zip(sorted(lmap),lp["request"]["selected_rows"]));rt=dict(zip(sorted(rmap),rp["request"]["selected_rows"]))
 total=0;unchanged=0
 for p,w in zip(pairs,compare["row_witnesses"]):
  a,b=p["left_index"],p["right_index"];x,y=lmap[a],rmap[b]
  equal=sum(type(v) is type(z) and v==z for v,z in zip(x,y));total+=equal;unchanged+=equal==4
  require(w["left_index"]==a and w["right_index"]==b and w["unchanged"]==(equal==4))
  require(w["left_content_sha256"]==E.digest(lt[a]) and w["right_content_sha256"]==E.digest(rt[b]))
  require(w["cell_counts"]==dict(unchanged=equal,same_type_changed=4-equal,type_changed=0))
 require(compare["counts"]==dict(paired_rows=len(pairs),unchanged_rows=unchanged,changed_rows=len(pairs)-unchanged,compared_cells=4*len(pairs),
  unchanged_cells=total,same_type_changed_cells=4*len(pairs)-total,type_changed_cells=0))
 result=dict(schema="pocket.lattice.l20.slice_a4.v1",scope="Exact complete named support selections under two distinct supplied diagnostic roots and explicit caller pairing; no identity or hidden-row inference.",
  input_sha256=E.digest(req),rule_names=sorted(ns),rule_axis_sha256=C.sha(lr),left=l,right=r,comparison_sha256=E.digest(compare),comparison=compare,
  raw_payload_disclosed=False,record_identity_inferred=False,full_table_comparison_performed=False,source_authenticity_verified=False)
 require(len(E.canon(result))+1<=MAX_OUT);return result
def main():
 try:
  require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
  p=C.A.l01;q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=p._object,parse_int=p._integer,parse_float=p._real,parse_constant=p._constant)
  sys.stdout.buffer.write(E.canon(audit(q))+b"\n");return 0
 except (ValueError,TypeError,KeyError,StopIteration,UnicodeError,RecursionError,OverflowError,OSError):
  print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
