"""Inert typed CSV for a single explicitly supplied interval depth coverage worksheet."""
import csv,hashlib,io,json,re,sys
from pathlib import Path
from depth_coverage import coverage
PIN="71a9a1ed3686c7e4332904eacac04a11abba0abf7813e590b7ad1490fbb6dd25"
HEADER=("row_type","key","value","relative_start_second","relative_end_second","status","interval_id","source_unit","source_depth","exact_depth_mm")
def enc(v):
    if v is None:return "n:"
    if type(v) is int:return "i:"+str(v)
    if type(v) is bool:return "b:"+("true" if v else "false")
    if type(v) is str:return "s:"+v
    raise ValueError("unsupported value")
def dec(s):
    if s=="n:":return None
    if s.startswith("s:"):return s[2:]
    if s=="b:true":return True
    if s=="b:false":return False
    if re.fullmatch(r"i:(?:0|[1-9][0-9]{0,8})",s):return int(s[2:])
    raise ValueError("invalid typed cell")
def export_csv(a):
    if hashlib.sha256(Path(__file__).with_name("depth_coverage.py").read_bytes()).hexdigest()!=PIN:raise ValueError("coverage source mismatch")
    r=coverage(a);l=r["ledger"];lo,hi=l["window"];byid={x["id"]:x for x in l["intervals"]}
    raw=json.dumps(r,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")
    meta={"schema":"interval-coverage-v1","series":l["series"],"start_second":lo,"end_second":hi,"window_seconds":hi-lo,"source_interval_count":len(l["intervals"]),"segment_count":len(r["segments"]),"known_depth_mm":l["known_depth_mm"],"complete":l["complete"],"zero_intervals":l["zero_intervals"],"observed_seconds":l["observed_seconds"],"null_seconds":l["null_seconds"],"gap_seconds":l["gap_seconds"],"coverage_observed":r["coverage"]["observed"],"coverage_reported_null":r["coverage"]["reported_null"],"coverage_unsampled_gap":r["coverage"]["unsampled_gap"],"canonical_receipt_sha256":hashlib.sha256(raw).hexdigest()}
    s=io.StringIO(newline="");w=csv.writer(s,lineterminator="\r\n");w.writerow(HEADER)
    for k,v in meta.items():w.writerow([enc(x) for x in ("smeta",k,v,None,None,None,None,None,None,None)])
    for x in r["segments"]:
        i=byid.get(x["interval_id"])
        w.writerow([enc(v) for v in ("segment",None,None,x["start"],x["end"],x["status"],x["interval_id"],i["unit"] if i else None,i["depth"] if i else None,i["depth_mm"] if i else None)])
    return s.getvalue()
def restore_csv(s):
    if type(s) is not str or len(s)>1_000_000:raise ValueError("bounded CSV required")
    try:rows=list(csv.reader(io.StringIO(s,newline=""),strict=True))
    except csv.Error as e:raise ValueError("invalid CSV") from e
    if not rows or tuple(rows[0])!=HEADER or len(rows)>2067:raise ValueError("schema or row bound")
    meta={};intervals=[]
    for row in rows[1:]:
        if len(row)!=10:raise ValueError("schema width")
        kind,key,val,start,end,status,i,u,d,mm=map(dec,row)
        if kind=="smeta":
            if type(key) is not str or key in meta:raise ValueError("invalid metadata")
            meta[key]=val
        elif kind=="segment":
            if i is not None:
                intervals.append({"id":i,"series":meta.get("series"),"start":start,"end":end,"unit":u,"depth":d})
        else:raise ValueError("unknown row kind")
    a={"start_second":meta.get("start_second"),"end_second":meta.get("end_second"),"series":meta.get("series"),"intervals":intervals}
    if export_csv(a)!=s:raise ValueError("noncanonical or changed CSV")
    return a
if __name__=="__main__":
    if sys.argv[1:]==["restore"]:
        print(json.dumps(restore_csv(sys.stdin.buffer.read().decode("utf-8")),sort_keys=True,indent=2))
    elif not sys.argv[1:]:
        sys.stdout.buffer.write(export_csv(json.load(sys.stdin)).encode("utf-8"))
    else:raise SystemExit("usage: interval_coverage_csv.py [restore]")
