"""Inert, typed CSV representation of the full signed mixed-unit rounding receipt."""
import csv,hashlib,io,sys
from pathlib import Path
PIN="9bd50aa79f2043951b298959de77b9c9a4e15508b4bd3171fd189c2f59e0691a"
HEADER=["section","key","value","id","original_value","input_unit","normalized_value","round_input","allocated_units","rounded_value","independent_units","adjustment_units","exact_error_units"]
def pack(v):
    if type(v)is str:return "s:"+v
    if type(v)is int:return "i:"+str(v)
    raise ValueError("unexpected receipt type")
def un(v):
    if v.startswith("s:"):return v[2:]
    if v.startswith("i:"):return int(v[2:])
    raise ValueError("unknown literal type")
def restore(raw):
    rows=csv.reader(io.StringIO(raw.decode(),newline=""),strict=True)
    if next(rows,None)!=HEADER:raise ValueError("header mismatch")
    d={"normalized_rows":[],"rounding":{"rows":[]}}
    for row in rows:
        if len(row)!=13:raise ValueError("invalid row")
        s,k,v,*rest=row
        if s in ("metadata","summary"):
            dest=d if s=="metadata" else d["rounding"]
            if any(rest) or k in dest:raise ValueError("duplicate or malformed field")
            dest[k]=un(v)
        elif s=="row":
            if v!="" or un(k)!=len(d["normalized_rows"]):raise ValueError("row order mismatch")
            i,o,u,n,ri,a,rv,ind,adj,e=map(un,rest)
            d["normalized_rows"].append({"id":i,"original_value":o,"input_unit":u,"normalized_value":n})
            d["rounding"]["rows"].append({"id":i,"input":ri,"allocated_units":a,"rounded_value":rv,"independent_units":ind,"adjustment_units":adj,"exact_error_units":e})
        else:raise ValueError("unknown section")
    return d
def export(raw):
    p=Path(__file__).resolve().with_name("unit_round.py")
    if hashlib.sha256(p.read_bytes()).hexdigest()!=PIN:raise ValueError("unit rounding dependency mismatch")
    from unit_round import evaluate
    d=evaluate(raw);r=d["rounding"]
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(HEADER)
    for k,v in sorted(d.items()):
        if k not in ("normalized_rows","rounding"):w.writerow(["metadata",k,pack(v)]+[""]*10)
    for k,v in sorted(r.items()):
        if k!="rows":w.writerow(["summary",k,pack(v)]+[""]*10)
    if len(d["normalized_rows"])!=len(r["rows"]):raise ValueError("row count mismatch")
    for i,(a,b) in enumerate(zip(d["normalized_rows"],r["rows"])):
        if a["id"]!=b["id"]:raise ValueError("row identity mismatch")
        values=[a[k] for k in ("id","original_value","input_unit","normalized_value")]+[b[k] for k in ("input","allocated_units","rounded_value","independent_units","adjustment_units","exact_error_units")]
        w.writerow(["row",pack(i),""]+list(map(pack,values)))
    result=s.getvalue().encode()
    if len(result)>524288 or restore(result)!=d:raise ValueError("roundtrip or size mismatch")
    return result
def main():
    try:result=export(sys.stdin.buffer.read(65537))
    except (ValueError,TypeError,UnicodeError,OSError,csv.Error,RecursionError):print("Invalid signed rounding CSV input",file=sys.stderr);return 2
    sys.stdout.buffer.write(result);return 0
if __name__=="__main__":raise SystemExit(main())
