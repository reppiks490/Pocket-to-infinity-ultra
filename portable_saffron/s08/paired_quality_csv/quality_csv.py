"""Inert typed per-field quality summary CSV; original detail receipt stays JSON."""
import csv,hashlib,io,json,sys
from pathlib import Path
PIN="5241e2255797d77e71837ff9759bbb92b33b24762ef420776570c07213f8514d"
CATS=("absent","null","blank","zero","boolean","integer","text")
STATES=("agreed","conflict","left_only","right_only","both_absent")
HEADER=["section","key","value"]+[s+"_"+k for s in ("left","right") for k in CATS]+["status_"+k for k in STATES]+["both_present","both_nonblank_nonnull","agreement_fraction"]
def pack(v):
    if v is None:return "n:"
    if type(v)is str:return "s:"+v
    if type(v)is int:return "i:"+str(v)
    raise ValueError("invalid summary scalar")
def un(v):
    if v=="n:":return None
    if v.startswith("s:"):return v[2:]
    if v.startswith("i:"):return int(v[2:])
    raise ValueError("invalid prefix")
def restore(raw):
    rows=csv.reader(io.StringIO(raw.decode(),newline=""),strict=True)
    if next(rows,None)!=HEADER:raise ValueError("invalid header")
    d={"fields":[]}
    for row in rows:
        if len(row)!=len(HEADER):raise ValueError("invalid row")
        s,k,v,*rest=row
        if s=="metadata":
            if any(rest) or k in d:raise ValueError("invalid metadata")
            d[k]=un(v)
        elif s=="field":
            if v!="":raise ValueError("invalid field row")
            x=list(map(un,rest));d["fields"].append({"field":un(k),"left":dict(zip(CATS,x[:7])),"right":dict(zip(CATS,x[7:14])),"statuses":dict(zip(STATES,x[14:19])),"both_present":x[19],"both_nonblank_nonnull":x[20],"agreement_fraction":x[21]})
        else:raise ValueError("invalid section")
    return d
def export(raw):
    p=Path(__file__).resolve().with_name("pair_quality.py")
    if hashlib.sha256(p.read_bytes()).hexdigest()!=PIN:raise ValueError("dependency mismatch")
    from pair_quality import evaluate
    d=evaluate(raw);detail=d.pop("pair_receipts")
    d["pair_receipts_sha256"]=hashlib.sha256(json.dumps(detail,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(HEADER)
    for k,v in sorted(d.items()):
        if k!="fields":w.writerow(["metadata",k,pack(v)]+[""]*22)
    for f in d["fields"]:
        vals=[f[side][k] for side in ("left","right") for k in CATS]+[f["statuses"][k] for k in STATES]+[f["both_present"],f["both_nonblank_nonnull"],f["agreement_fraction"]]
        w.writerow(["field",pack(f["field"]),""]+list(map(pack,vals)))
    result=s.getvalue().encode()
    if len(result)>524288 or restore(result)!=d:raise ValueError("summary roundtrip failure")
    return result
def main():
    try:sys.stdout.buffer.write(export(sys.stdin.buffer.read(262145)))
    except (ValueError,TypeError,UnicodeError,OSError,csv.Error,RecursionError):print("Invalid quality CSV input",file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
