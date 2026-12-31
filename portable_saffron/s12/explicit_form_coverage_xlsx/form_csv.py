"""Deterministic inert CSV of explicit applicability coverage; verify against input."""
import csv, hashlib, io, json, sys
from form_coverage import audit,parse
HEADER=("kind","row_id","field","declared_type","role","state","value_type","value_json","unexpected_nonblank","required","valid","coverage","detail_json")
def canon(v):
    return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"))
def literal(v):
    return "json:"+canon(v)
def line(**kw):
    return [str(kw[k]) if k in kw and kw[k] is not None else "" for k in HEADER]
def grid(request):
    a=audit(request);s=a["summary"]
    out=[list(HEADER),line(kind="summary",required=s["required"],valid=s["required_valid"],coverage=s["required_fraction"],detail_json=literal(s)),
         line(kind="digest",detail_json="sha256:"+hashlib.sha256(canon(a).encode()).hexdigest())]
    for k,f in a["fields"].items():
        out.append(line(kind="field",field=k,declared_type=f["type"],required=f["required"],valid=f["required_valid"],coverage=f["required_fraction"],detail_json=literal(f)))
    for r in a["rows"]:
        out.append(line(kind="row",row_id=r["id"],required=r["required"],valid=r["required_valid"],coverage=r["required_fraction"]))
        for c in r["cells"]:
            has="value" in c
            v=c.get("value");t="absent" if not has else "null" if v is None else {bool:"boolean",int:"integer",str:"text"}[type(v)]
            out.append(line(kind="cell",row_id=r["id"],field=c["field"],declared_type=a["fields"][c["field"]]["type"],role=c["role"],state=c["state"],value_type=t,value_json=literal(v) if has else "",unexpected_nonblank=str(c["unexpected_nonblank"]).lower()))
    return out
def export(request):
    f=io.StringIO(newline="")
    csv.writer(f,lineterminator="\r\n").writerows(grid(request));return f.getvalue()
def verify(request,text):
    return type(text) is str and text==export(request)
def main():
    try:sys.stdout.buffer.write(export(parse(sys.stdin.read(2_000_001))).encode("utf-8"))
    except (ValueError,TypeError,RecursionError) as exc:
        print(str(exc),file=sys.stderr);return 2
    return 0
if __name__=="__main__":sys.exit(main())
