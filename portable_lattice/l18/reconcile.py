"""L18 — independent exact-Decimal source-claim compatibility audit."""
from collections import Counter,defaultdict
from datetime import datetime
from decimal import Context,Decimal,localcontext
import json,re,sys

MAX_CLAIMS=2000
MAX_LABEL_BYTES=128
MAX_INPUT_BYTES=2*1024*1024
DECIMAL=re.compile(r"[+-]?[0-9]{1,32}(?:\.[0-9]{1,32})?\Z")
UTC=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\Z")
CLAIM_KEYS={"measurement_id","window_start","window_end","unit","source_id","revision_id","value"}


def _schema(v,k):
    if type(v) is not dict or set(v)!=k:raise ValueError("invalid_schema")
def _label(v):
    if type(v) is not str or not v.strip() or len(v)>MAX_LABEL_BYTES:raise ValueError("invalid_label")
    try:
        if len(v.encode("utf-8","strict"))>MAX_LABEL_BYTES:raise ValueError("invalid_label")
    except UnicodeEncodeError:raise ValueError("invalid_label") from None
    return v
def _time(v):
    if type(v) is not str or not UTC.fullmatch(v):raise ValueError("invalid_timestamp")
    try:datetime.strptime(v,"%Y-%m-%dT%H:%M:%SZ")
    except ValueError:raise ValueError("invalid_timestamp") from None
    return v
def _decimal(v):
    if type(v) is not str or len(v)>66 or not DECIMAL.fullmatch(v):raise ValueError("invalid_decimal")
    return Decimal(v)
def _text(v):
    if not v:return "0"
    s=format(v,"f")
    return s.rstrip("0").rstrip(".") if "." in s else s
def _context(g):
    m,start,end,unit=g
    return dict(measurement_id=m,window_start=start,window_end=end,unit=unit)
def _identity(i):
    return dict(measurement_id=i[0],source_id=i[1],revision_id=i[2])

def audit(spec:dict)->dict:
    """Group by exact comparable context; repeated and conflicting identities remain visible."""
    _schema(spec,{"claims","tolerance"})
    tol=_decimal(spec["tolerance"])
    if tol<0:raise ValueError("negative_tolerance")
    rows=spec["claims"]
    if type(rows) is not list or len(rows)>MAX_CLAIMS:raise ValueError("invalid_claims")
    identities=defaultdict(Counter)
    groups=defaultdict(set)
    for row in rows:
        _schema(row,CLAIM_KEYS)
        g=(_label(row["measurement_id"]),_time(row["window_start"]),_time(row["window_end"]),_label(row["unit"]))
        if not g[1]<g[2]:raise ValueError("invalid_window")
        i=(g[0],_label(row["source_id"]),_label(row["revision_id"]))
        val=_decimal(row["value"])
        identities[i][g,val]+=1
        groups[g].add((i,val))
    repeats,conflicts=[],[]
    conflict_ids=set()
    for i,items in sorted(identities.items()):
        variants=[]
        for (g,val),count in sorted(items.items()):
            detail={**_context(g),"value":_text(val),"count":count}
            if count>1:repeats.append({**_identity(i),**detail})
            variants.append(detail)
        if len(variants)>1:
            conflicts.append({**_identity(i),"variants":variants})
            conflict_ids.add(i)
    result=[]
    with localcontext(Context(prec=140)) as ctx:
        # At most 32 integral and 32 fractional digits per input: subtraction
        # requires at most 65 significant digits including carry.
        ctx.prec=140
        for g,claims in sorted(groups.items()):
            by_source=defaultdict(list)
            for i,v in sorted(claims):
                by_source[i[1]].append((i[2],v))
            values=[v for _,v in claims]
            lo,hi=min(values),max(values)
            sources=sorted(by_source)
            compared=len(sources)>1
            max_cross=None
            if compared:
                highs=sorted((max(v for _,v in by_source[s]),s) for s in sources)
                for s in sources:
                    oth=highs[-1] if highs[-1][1]!=s else highs[-2]
                    d=oth[0]-min(v for _,v in by_source[s])
                    max_cross=d if max_cross is None else max(max_cross,d)
            result.append({**_context(g),"comparable":compared,"source_count":len(sources),
                           "unique_claims":len(claims),"minimum":_text(lo),"maximum":_text(hi),
                           "spread":_text(hi-lo),"cross_source_spread":_text(max_cross) if compared else None,
                           "tolerance_disagreement":max_cross>tol if compared else None,
                           "ambiguous_sources":[s for s in sources if len(by_source[s])>1],
                           "revision_conflict":any(i in conflict_ids for i,_ in claims),
                           "sources":[{"source_id":s,"claims":[{"revision_id":rid,"value":_text(v)}
                                                               for rid,v in by_source[s]]} for s in sources]})
    return {"tolerance":_text(tol),"counts":{"input_claims":len(rows),"unique_claims":sum(len(x) for x in groups.values()),
                                          "comparable_groups":sum(x["comparable"] for x in result),
                                          "groups":len(result)},
            "groups":result,"repeated_revisions":repeats,"conflicting_revisions":conflicts}

def _unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate_json_key")
        d[k]=v
    return d
def _number(_):raise ValueError("unexpected_number")
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:raise ValueError("input_too_large")
        r=audit(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_unique,parse_int=_number,
                           parse_float=_number,parse_constant=_number))
    except (UnicodeError,RecursionError,json.JSONDecodeError):r={"error":"invalid_json"};status=2
    except ValueError as exc:r={"error":str(exc)};status=2
    else:status=0
    print(json.dumps(r,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False))
    return status
if __name__=="__main__":raise SystemExit(main())

