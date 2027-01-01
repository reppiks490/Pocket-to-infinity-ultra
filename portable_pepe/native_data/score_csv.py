"""Inert typed CSV of bounded synthetic weighted score results."""
import csv,io,hashlib,json,sys
from score_coverage import audit
from score_round import parse
HEADER=("kind","id","status","weight","maximum","earned_type","earned_json","percent_exact","display_percent","meets_exact","meets_display","rounding_changes_threshold","detail_value")
METRICS=("total_items","observed_items","total_weight","observed_weight","weight_coverage","lower_percent","upper_percent","threshold_state")
SCORE_KEYS=("percent_exact","threshold_exact","display_percent","meets_exact","meets_display","rounding_changes_threshold","mode","places")
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False)
def j(v):return "json:"+canon(v)
def line(**k):return ["" if k.get(x) is None else str(k[x]).lower() if type(k[x]) is bool else str(k[x]) for x in HEADER]
def grid(req):
    a=audit(req);s=a["summary"]
    rows=[list(HEADER)]
    for k in ("threshold_percent","places","mode"):rows.append(line(kind="policy",id=k,detail_value=j(a["policy"][k])))
    for k in METRICS:rows.append(line(kind="summary",id=k,detail_value=j(s[k])))
    for k in SCORE_KEYS:rows.append(line(kind="observed_score",id=k,detail_value=j((s["observed_score"] or {}).get(k))))
    rows.append(line(kind="digest",detail_value="sha256:"+hashlib.sha256(canon(a).encode()).hexdigest()))
    for r in a["items"]:
        o=r.get("observation");v=o.get("earned") if o is not None else None
        t="absent" if o is None else "missing" if "earned" not in o else "null" if v is None else {bool:"boolean",str:"text",int:"integer",float:"number"}[type(v)]
        score=r["score"] or {}
        rows.append(line(kind="item",id=r["id"],status=r["status"],weight=r["weight"],maximum=r["maximum"],earned_type=t,earned_json="" if t in ("absent","missing") else j(v),**{k:score.get(k) for k in ("percent_exact","display_percent","meets_exact","meets_display","rounding_changes_threshold")}))
    return rows
def export(req):
    f=io.StringIO(newline="");csv.writer(f,lineterminator="\r\n").writerows(grid(req));return f.getvalue()
def verify(req,s):return type(s) is str and s==export(req)
if __name__=="__main__":
    try:sys.stdout.buffer.write(export(parse(sys.stdin.read(500001))).encode("utf-8"))
    except (ValueError,TypeError,RecursionError) as exc:print(str(exc),file=sys.stderr);raise SystemExit(2)
