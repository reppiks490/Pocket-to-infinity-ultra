"""Sparse two-axis abstract mass coverage; full reference gated on all inputs."""
import json,sys
from fractions import Fraction as F
from mass_reference import labels,parse,load
from mass_display import settings,display,cell
STATES=("absent","null","blank","invalid","observed")
def sparse(d):
    if not isinstance(d,dict) or set(d)!={"rows","columns","values","places","mode"}:raise ValueError("invalid input")
    rows,cols=labels(d["rows"]),labels(d["columns"]);v=d["values"];p,m=d["places"],d["mode"];settings(p,m)
    if not isinstance(v,dict) or set(v)-set(rows) or any(not isinstance(x,dict) or set(x)-set(cols) for x in v.values()):raise ValueError("undeclared row/column or invalid mapping")
    records=[];known={};counts=dict.fromkeys(STATES,0)
    for r in rows:
        for c in cols:
            row=v.get(r,{});x=row.get(c)
            if c not in row:s="absent"
            elif x is None:s="null"
            elif isinstance(x,str) and not x.strip():s="blank"
            else:
                try:known[r,c]=parse(x);s="observed"
                except ValueError:s="invalid"
            counts[s]+=1
            records.append({"row":r,"column":c,"present":c in row,"raw":x,"state":s,"mass":str(known[r,c]) if (r,c) in known else None})
    def summaries(axis,keys,need):
        out=[]
        for k in keys:
            vs=[x for rc,x in known.items() if rc[axis]==k];s=sum(vs,F(0));done=len(vs)==need
            out.append({"id":k,"required":need,"observed":len(vs),"known_subtotal":str(s) if vs else None,"full_total":str(s) if done else None})
        return out
    complete=len(known)==len(rows)*len(cols)
    full=display({"rows":rows,"columns":cols,"values":[[str(known[r,c]) for c in cols] for r in rows],"places":p,"mode":m}) if complete else None
    full_cells={(x["row"],x["column"]):x for x in full["cells"]} if full else {}
    for rec in records:
        x=full_cells.get((rec["row"],rec["column"]))
        rec.update(mass_display=cell(rec["mass"],p,m),reference=x["reference"] if x else None,difference=x["difference"] if x else None,reference_display=x["reference_display"] if x else None,difference_display=x["difference_display"] if x else None)
    return {"rows":rows,"columns":cols,"declared":len(records),"observed":len(known),"unavailable":len(records)-len(known),"complete":complete,"counts":counts,"row_coverage":summaries(0,rows,len(cols)),"column_coverage":summaries(1,cols,len(rows)),"known_subtotal":str(sum(known.values(),F(0))) if known else None,"full_total":full["total"] if full else None,"reference_status":"defined" if full and full["reference_defined"] else "undefined_zero_total" if complete else "unavailable_incomplete","normalized_half_l1":full["normalized_half_l1"] if full else None,"normalized_half_l1_display":full["normalized_half_l1_display"] if full else None,"records":records,"places":p,"mode":m,"scope":"Reference computed only from complete declared synthetic mass table with positive total; observed subtotal is not a full total; no imputation."}
def main():
    try:print(json.dumps(sparse(load(sys.stdin.read(65537))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
