"""Exact typed material coverage grid; inert JSON-prefixed raw stock."""
import csv,io,json,hashlib,sys
from material_batch import audit
from pack_plan import parse
HEADER=("kind","id","unit","status","per_batch","required","pack_size","stock_unit","stock_type","stock_json","shortfall","packs","pack_quantity","remaining","detail_json")
def canon(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False)
def literal(v):return "json:"+canon(v)
def line(**k):return ["" if k.get(x) is None else str(k[x]) for x in HEADER]
def grid(req):
    a=audit(req);s=a["summary"]
    out=[list(HEADER),line(kind="summary",detail_json=literal({"batches":a["batches"],**s})),line(kind="digest",detail_json="sha256:"+hashlib.sha256(canon(a).encode()).hexdigest())]
    for r in a["items"]:
        stock=r.get("stock");v=stock.get("available") if stock is not None else None
        if stock is None:t="absent"
        elif "available" not in stock:t="missing"
        elif v is None:t="null"
        else:t={str:"text",bool:"boolean",int:"integer",float:"number"}[type(v)]
        calc=r["plan"] or {}
        out.append(line(kind="item",id=r["id"],unit=r["unit"],status=r["status"],per_batch=r["per_batch"],required=r["required"],pack_size=r["pack_size"],stock_unit=stock["unit"] if stock is not None else "",stock_type=t,stock_json="" if t in ("absent","missing") else literal(v),**{k:calc.get(k) for k in ("shortfall","packs","pack_quantity","remaining")}))
    return out
def export(req):
    f=io.StringIO(newline="");csv.writer(f,lineterminator="\r\n").writerows(grid(req));return f.getvalue()
def verify(req,s):return type(s) is str and s==export(req)
if __name__=="__main__":
    try:sys.stdout.buffer.write(export(parse(sys.stdin.read(500001))).encode("utf-8"))
    except (ValueError,TypeError,RecursionError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)
