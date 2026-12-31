"""Produce a lossless inert CSV of the fixed weighted-trim typed receipt."""
import csv,hashlib,io,json,sys
from pathlib import Path
PIN="b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558"
LIMIT=65536
HEADER=["kind","key","value","weight","retained_weight"]
def export(raw):
    path=Path(__file__).resolve().with_name("weighted_trim.py")
    if hashlib.sha256(path.read_bytes()).hexdigest()!=PIN:raise ValueError("pinned weighted trim dependency mismatch")
    from weighted_trim import evaluate
    d=evaluate(raw)
    out=io.StringIO(newline="")
    writer=csv.writer(out,lineterminator="\r\n")
    writer.writerow(HEADER)
    for key,value in sorted(d.items()):
        if key=="bins":continue
        if type(value) is int:v="i:"+str(value)
        elif type(value) is str:v="s:"+value
        else:raise ValueError("unexpected typed receipt field")
        writer.writerow(["field",key,v,"",""])
    for row in d["bins"]:
        writer.writerow(["bin","s:"+row["value"],"","r:"+row["weight"],"r:"+row["retained_weight"]])
    data=out.getvalue().encode("utf8")
    if len(data)>262144:raise ValueError("CSV above output bound")
    restored={"bins":[]}
    rows=csv.reader(io.StringIO(data.decode("utf8"),newline=""),strict=True)
    if next(rows)!=HEADER:raise ValueError("header mismatch")
    for kind,k,v,w,r in rows:
        if kind=="field":
            if k in restored:raise ValueError("duplicate field")
            if v.startswith("i:"):restored[k]=int(v[2:])
            elif v.startswith("s:"):restored[k]=v[2:]
            else:raise ValueError("unknown value type")
        elif kind=="bin" and k.startswith("s:") and w.startswith("r:") and r.startswith("r:"):
            restored["bins"].append({"value":k[2:],"weight":w[2:],"retained_weight":r[2:]})
        else:raise ValueError("unknown row")
    if restored!=d:raise ValueError("typed roundtrip differs")
    return data
def main():
    try:out=export(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,OSError,RecursionError,csv.Error) as e:
        print("Invalid input:",e,file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
