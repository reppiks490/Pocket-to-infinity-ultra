"""Three fixed in-process productivity adapters for reviewed Pocket source.
The integrating runtime must verify exact module SHA-256 pins before import.
No command execution, provider access, arbitrary file inputs or external writes.
"""
from collections import Counter
from fractions import Fraction
import csv,hashlib,json,math,re
from saffron_compact_coverage import compact as compact_receipt
from saffron_weighted_influence import evaluate as weighted_eval
from saffron_coverage_csv import export as export_coverage
from saffron_coverage_import import reconstruct as reconstruct_coverage
RATIONAL_CAP=999999999999999999
TOKEN=re.compile(r"[+-]?[0-9]{1,18}(?:/[0-9]{1,18}|\.[0-9]{1,12})?\Z")
def digest(b):return hashlib.sha256(b).hexdigest()
def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate JSON field")
        d[k]=v
    return d
def parse_rational(x):
    if type(x) is not str or not TOKEN.fullmatch(x):raise ValueError("expected bounded decimal or numerator/denominator string")
    try:return Fraction(x)
    except ZeroDivisionError:raise ValueError("zero denominator") from None
def scale_for(xs):
    s=1
    for x in xs:
        s=math.lcm(s,x.denominator)
        if s>RATIONAL_CAP:raise ValueError("common denominator exceeds 18 digits")
    return s
def scaled_integer(x,s):
    n=x*s
    if n.denominator!=1 or abs(n)>RATIONAL_CAP:raise ValueError("scaled integer exceeds 18 digits")
    return str(n.numerator)
def rational_influence(raw):
    """Exact original rational-influence transformation, direct weighted core."""
    if type(raw) is not bytes or len(raw)>65536:raise ValueError("input exceeds 65536 bytes or invalid input")
    a=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if type(a) is not dict or set(a)!={"observations"}:raise ValueError("expected observations envelope")
    rows=a["observations"]
    if type(rows) is not list or not 1<=len(rows)<=64:raise ValueError("expected 1–64 observations")
    vals=[];weights=[];seen=set()
    for r in rows:
        if type(r) is not dict or set(r)!={"id","value","weight"}:raise ValueError("invalid row")
        name=r["id"]
        if type(name) is not str or not 1<=len(name)<=128 or name in seen:raise ValueError("duplicate or invalid ID")
        seen.add(name);v,w=parse_rational(r["value"]),parse_rational(r["weight"])
        if w<0:raise ValueError("negative weight")
        vals.append(v);weights.append(w)
    vs,ws=scale_for(vals),scale_for(weights)
    converted={"observations":[{"id":r["id"],"value":scaled_integer(v,vs),"weight":scaled_integer(w,ws)} for r,v,w in zip(rows,vals,weights)]}
    transformed=json.dumps(converted,ensure_ascii=True,separators=(",",":")).encode()
    result=weighted_eval(transformed)
    if result["input_sha256"]!=digest(transformed):raise ValueError("core input receipt mismatch")
    def unscale(x,s):return None if x is None else str(Fraction(x)/s)
    result["weighted_mean"]=unscale(result["weighted_mean"],vs)
    result["total_weight"]=unscale(result["total_weight"],ws)
    for row in result["observations"]:
        row["leave_one_out_mean"]=unscale(row["leave_one_out_mean"],vs)
        row["delta"]=unscale(row["delta"],vs)
    result["core_input_sha256"]=result.pop("input_sha256")
    result.update(schema="saffron-rational-influence-adapter-v1",input_sha256=digest(raw),
                  core_sha256="b7f9c193a74eb99290777cb8b8fe5030c0b9d8e784fb8869b4e7ba6352adeea4",value_scale=str(vs),weight_scale=str(ws),
                  convention="explicit common integer scaling; descriptive exact rational influence only")
    return result
def capacity_worksheet(raw):
    """Original capacity worksheet arithmetic over the directly validated receipt."""
    if type(raw) is not bytes or len(raw)>1048576:raise ValueError("input exceeds 1048576 bytes or invalid input")
    data=json.loads(compact_receipt(raw))
    per_id=Counter();hist=Counter()
    for row in data["segments"]:
        days=row["days"];ids=row["ids"];hist[len(ids)]+=days
        for name in ids:per_id[name]+=days
    assignments=sum(per_id.values())
    if assignments!=sum(active*days for active,days in hist.items()):raise ValueError("assignment totals disagree")
    total=data["days"];covered=data["covered_days"]
    return {"schema":"saffron-coverage-capacity-worksheet-v1",
      "receipt_sha256":digest(raw),"source_input_sha256_label":data["input_sha256"],
      "horizon_days":total,"covered_days":covered,"overlap_days":data["overlap_days"],"uncovered_days":data["uncovered_days"],
      "assignment_days":assignments,"covered_fraction":str(Fraction(covered,total)),
      "average_active_all":str(Fraction(assignments,total)),"average_active_covered":str(Fraction(assignments,covered)) if covered else None,
      "peak_active":max(hist),"active_day_histogram":[{"active":active,"days":hist[active]} for active in sorted(hist)],
      "per_id_days":[{"id":name,"days":per_id[name]} for name in sorted(per_id)],
      "limitations":"Civil-date counts only, not workdays, hours, cost, capacity constraints or authenticated source truth."}
def coverage_roundtrip_csv(raw):
    """Release an inert UTF-8 CSV only after exact fixed typed reconstruction."""
    if type(raw) is not bytes or len(raw)>1048576:raise ValueError("input exceeds 1048576 bytes or invalid input")
    compact=compact_receipt(raw)
    data=export_coverage(compact)
    if len(data)>262144:raise ValueError("CSV exceeds 262144 bytes; use compact JSON or reduce source scope")
    try:restored=reconstruct_coverage(data)
    except csv.Error:raise ValueError("CSV parse refused") from None
    if restored!=json.loads(compact):raise ValueError("typed CSV roundtrip differs")
    return data
