"""Inert, fully reversible typed result CSV for exact mixed-unit weighted trim."""
import csv,hashlib,io,sys
from pathlib import Path
PIN="c0fcdfdee3fb8e87bfc31dbc57ff441d7c112eaa63ea9514bd9f58d89c3722fe"
HEADER=["section","key","value","input_unit","normalized_value","weight","retained_weight"]
def pack(v):
    if type(v)is str:return "s:"+v
    if type(v)is int:return "i:"+str(v)
    raise ValueError("unexpected receipt type")
def unpack(v):
    if v.startswith("s:"):return v[2:]
    if v.startswith("i:"):return int(v[2:])
    raise ValueError("unknown prefix")
def export(raw):
    p=Path(__file__).resolve().with_name("unit_trim.py")
    if hashlib.sha256(p.read_bytes()).hexdigest()!=PIN:raise ValueError("unit worksheet dependency mismatch")
    from unit_trim import evaluate
    d=evaluate(raw)
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(HEADER)
    for k,v in sorted(d.items()):
        if k not in ("normalized_observations","worksheet"):w.writerow(["metadata",k,pack(v),"","","",""])
    for i,r in enumerate(d["normalized_observations"]):
        w.writerow(["observation",pack(i),pack(r["input_value"]),pack(r["input_unit"]),pack(r["normalized_value"]),pack(r["weight"]),""])
    for k,v in sorted(d["worksheet"].items()):
        if k!="bins":w.writerow(["worksheet",k,pack(v),"","","",""])
    for r in d["worksheet"]["bins"]:
        w.writerow(["bin",pack(r["value"]),"","","",pack(r["weight"]),pack(r["retained_weight"])])
    raw_csv=s.getvalue().encode("utf8")
    if len(raw_csv)>262144:raise ValueError("CSV output exceeds bound")
    read=csv.reader(io.StringIO(raw_csv.decode(),newline=""),strict=True)
    if next(read)!=HEADER:raise ValueError("header mismatch")
    result={"normalized_observations":[],"worksheet":{"bins":[]}}
    for kind,k,v,u,n,w,z in read:
        if kind in ("metadata","worksheet"):
            dest=result if kind=="metadata" else result["worksheet"]
            if k in dest:raise ValueError("duplicate field")
            dest[k]=unpack(v)
        elif kind=="observation":
            if unpack(k)!=len(result["normalized_observations"]):raise ValueError("row order mismatch")
            result["normalized_observations"].append({"input_value":unpack(v),"input_unit":unpack(u),"normalized_value":unpack(n),"weight":unpack(w)})
        elif kind=="bin":
            result["worksheet"]["bins"].append({"value":unpack(k),"weight":unpack(w),"retained_weight":unpack(z)})
        else:raise ValueError("unexpected section")
    if result!=d:raise ValueError("typed receipt roundtrip mismatch")
    return raw_csv
def main():
    try:out=export(sys.stdin.buffer.read(65537))
    except (ValueError,UnicodeError,OSError,RecursionError,csv.Error) as e:print("Invalid input:",e,file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
