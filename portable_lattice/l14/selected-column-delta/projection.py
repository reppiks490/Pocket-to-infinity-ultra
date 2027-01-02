"""Selected column diagnostics on actual verified full selected-row receipts."""
from collections import Counter
import hashlib,json,sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
 ("portable_lattice/l14/cross-root-comparison/cross_root_comparison.py",7450,"d989d0d545d8e1378a9051c41a9f134fae070d65492fabc256d00f4b9eb8b1b4"),
 ("portable_lattice/l14/multi-range-proof/multi_range.py",7075,"95fa929a0c64867fbe11ec35fd4ad1eeb345ffd253e1c43c950b64c4ac267181"),
 ("portable_lattice/l14/range-proof/range_proof.py",9284,"aa6fd0b080ced116b0ab4888ba92546d1581566d9eaf326be8e339f90697b114"),
 ("portable_lattice/l14/inert_table.py",6389,"fcd500019cc63038ee7e2fde271a13311c788003423bee36e03b8b823dc91c2a"),
)
MAX_WIRE=1024*1024
MAX_OUT=1024*1024
STATES=("unchanged","same_type_changed","type_changed")
ROW_CLASSES=("neither_changed","projection_only_changed","complement_only_changed","both_changed")
def require(ok):
 if not ok:raise ValueError("invalid_selected_column_delta")
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def _pins():
 checked=[]
 for rel,n,h in PINS:
  p=ROOT/rel;require(not p.is_symlink())
  with p.open("rb") as f:b=f.read(n+1)
  require(len(b)==n and hashlib.sha256(b).hexdigest()==h);checked.append((p,b))
 return checked
def _load():
 p,b=_pins()[0];m=ModuleType("_lattice_l14_v3_f_reviewed_E");m.__file__=str(p)
 exec(compile(b,str(p),"exec",dont_inherit=True),m.__dict__);return m
try:E=_load()
except (ValueError,OSError,ImportError,SyntaxError):
 if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
 raise
def _counts(c):return {k:c[k] for k in STATES}
def _types(c):return [dict(left_kind=k,right_kind=j,changed_count=n) for (k,j),n in sorted(c.items())]
def _hash(domain,**obj):return E.digest(dict(domain=domain,**obj))
def audit(req):
 _pins();exact(req,("comparison","comparison_sha256","columns"))
 require(len(E.canon(req))<=MAX_WIRE and E.is_digest(req["comparison_sha256"]))
 q=req["comparison"];report=E.audit(q);require(E.digest(report)==req["comparison_sha256"])
 l,lv,lmap=E.verified(q["left"]);r,rv,rmap=E.verified(q["right"])
 require(E.digest(lv)==report["left_receipt_sha256"] and E.digest(rv)==report["right_receipt_sha256"])
 h=l["header_tokens"];require(h==r["header_tokens"] and l["proof"]["header_sha256"]==r["proof"]["header_sha256"]==report["header_sha256"])
 n=report["columns"];require(len(h)==n)
 raw=req["columns"];require(type(raw) is list and 1<=len(raw)<=n)
 cols=[];seen=set()
 for z in raw:
  exact(z,("index","header_token_sha256"));i=z["index"]
  require(type(i) is int and 0<=i<n and i not in seen and E.is_digest(z["header_token_sha256"]))
  require(E.kind(h[i])=="string" and E.digest(h[i])==z["header_token_sha256"]);seen.add(i);cols.append(i)
 complement=[i for i in range(n) if i not in seen]
 spec=_hash("L14-V3-F-projection-spec-v1",header_sha256=report["header_sha256"],columns=raw)
 projected_total=Counter();complement_total=Counter();all_types=Counter();projected_types=Counter();complement_types=Counter();row_classes=Counter();per={i:Counter() for i in cols};per_types={i:Counter() for i in cols};out=[]
 require(len(q["pairs"])==len(report["row_witnesses"])==report["counts"]["paired_rows"])
 for pair,w in zip(q["pairs"],report["row_witnesses"]):
  a,b=pair["left_index"],pair["right_index"];x,y=lmap[a],rmap[b]
  require(w["left_index"]==a and w["right_index"]==b and w["left_content_sha256"]==E.digest(x) and w["right_content_sha256"]==E.digest(y))
  pc=Counter();cc=Counter();changes=[]
  for i in range(n):
   k,j=E.kind(x[i]),E.kind(y[i]);equal=x[i]==y[i]
   require(not equal or k==j)
   state="unchanged" if equal else "same_type_changed" if k==j else "type_changed"
   (pc if i in seen else cc)[state]+=1
   if i in seen:per[i][state]+=1
   if not equal:
    all_types[k,j]+=1
    if i in seen:
     projected_types[k,j]+=1;per_types[i][k,j]+=1
     changes.append(dict(column_index=i,left_kind=k,right_kind=j,left_token_sha256=E.digest(x[i]),right_token_sha256=E.digest(y[i])))
    else:complement_types[k,j]+=1
  require(sum(pc.values())==len(cols) and sum(cc.values())==len(complement))
  require(_counts(pc+cc)==w["cell_counts"] and w["unchanged"]==(pc["unchanged"]+cc["unchanged"]==n))
  pe=pc["unchanged"]==len(cols);ce=cc["unchanged"]==len(complement)
  label="neither_changed" if pe and ce else "projection_only_changed" if not pe and ce else "complement_only_changed" if pe else "both_changed"
  row_classes[label]+=1
  # These are content digests, not Merkle commitments. Pair-context digest
  # separately binds roots, proof receipt pins and original absolute indices.
  lc=_hash("L14-V3-F-projected-content-v1",projection_spec_sha256=spec,tokens=[x[i] for i in cols])
  rc=_hash("L14-V3-F-projected-content-v1",projection_spec_sha256=spec,tokens=[y[i] for i in cols])
  require((lc==rc)==pe)
  ctx=dict(left_root_sha256=l["expected_root"],right_root_sha256=r["expected_root"],left_receipt_sha256=report["left_receipt_sha256"],right_receipt_sha256=report["right_receipt_sha256"],
    left_index=a,right_index=b,projection_spec_sha256=spec)
  ordered=sorted(changes,key=lambda z:cols.index(z["column_index"]))
  out.append(dict(left_index=a,right_index=b,projection_equal=pe,complement_equal=ce,row_class=label,projection_counts=_counts(pc),complement_counts=_counts(cc),
    left_projected_content_sha256=lc,right_projected_content_sha256=rc,
    projected_cell_change_sha256=_hash("L14-V3-F-projected-cell-change-v1",context=ctx,changes=ordered),
    projected_content_context_sha256=_hash("L14-V3-F-projected-content-context-v1",context=ctx,left_content_sha256=lc,right_content_sha256=rc)))
  projected_total.update(pc);complement_total.update(cc)
 total=projected_total+complement_total
 require(total["unchanged"]==report["counts"]["unchanged_cells"] and total["same_type_changed"]==report["counts"]["same_type_changed_cells"] and total["type_changed"]==report["counts"]["type_changed_cells"])
 require(_types(all_types)==report["changed_cell_type_counts"] and projected_types+complement_types==all_types)
 require(row_classes["neither_changed"]==report["counts"]["unchanged_rows"] and sum(row_classes.values())==len(out))
 columns=[]
 for i,z in zip(cols,raw):
  c=per[i];require(sum(c.values())==len(out))
  columns.append(dict(index=i,header_token_sha256=z["header_token_sha256"],counts=_counts(c),changed_cell_type_counts=_types(per_types[i])))
 result=dict(schema="pocket.lattice.l14.selected_column_delta.v1",
 scope="Explicit projection of full selected token rows already verified under distinct roots. Diagnostic hashes, not a new Merkle root/proof or concealed column verification.",
 input_sha256=E.digest(req),comparison_sha256=req["comparison_sha256"],projection_spec_sha256=spec,
 left_root_sha256=l["expected_root"],right_root_sha256=r["expected_root"],left_receipt_sha256=report["left_receipt_sha256"],right_receipt_sha256=report["right_receipt_sha256"],
 header_sha256=report["header_sha256"],paired_rows=len(out),original_column_count=n,projected_column_count=len(cols),complement_column_count=len(complement),
 projected_counts=_counts(projected_total),complement_counts=_counts(complement_total),projected_changed_cell_type_counts=_types(projected_types),complement_changed_cell_type_counts=_types(complement_types),
 row_classes={k:row_classes[k] for k in ROW_CLASSES},columns=columns,pairs=out,
 new_merkle_root_created=False,independent_projection_proof_created=False,concealed_columns_verified=False,raw_tokens_disclosed=False,record_identity_inferred=False,full_table_comparison_performed=False)
 require(len(E.canon(result))+1<=MAX_OUT);return result
def main():
 try:
  require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_WIRE+1);require(len(raw)<=MAX_WIRE)
  p=E.B._dependency(check_disk=True)._dependency(check_disk=True)
  q=p._parse(raw);sys.stdout.buffer.write(E.canon(audit(q))+b"\n");return 0
 except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError,OSError):
  print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
