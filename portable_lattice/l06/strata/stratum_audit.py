"""L06-B fixed exact two-snapshot stratum-standardized missingness audit."""
from fractions import Fraction
import hashlib
import json
import math
import sys

from portable_lattice.l06.missingness import report

MAX_BYTES=2*1024*1024
MAX_ROWS=1000
MAX_STRATA=32
MAX_WEIGHT=1_000_000
MAX_INTEGER=(1<<53)-1
MAX_OUTPUT_BYTES=4*1024*1024
STATES=("absent","null","observed","unobserved")
FIELDS={"columns","before","after","weights"}
ERROR='{"error":{"code":"INVALID_INPUT","message":"Expected a bounded two-snapshot stratum missingness request."}}'


def _check(condition):
    if not condition:
        raise ValueError("invalid stratified request")


def _stable(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,
                      separators=(",",":")).encode("ascii")


def _sha(value):
    return hashlib.sha256(_stable(value)).hexdigest()


def _id(value):
    _check(type(value) is str and len(value)<=128 and bool(value.strip()))
    _check(len(value.encode("utf-8","strict"))<=128)
    return value


def _arr(value,limit):
    _check(type(value) is list and len(value)<=limit)
    return value


def _dict(value,keys):
    _check(type(value) is dict and set(value)==set(keys))
    return value


def _sides(data):
    result={}
    n=0
    for row in _arr(data,MAX_STRATA):
        _dict(row,("stratum_id","rows"))
        id=_id(row["stratum_id"])
        _check(id not in result)
        rows=_arr(row["rows"],MAX_ROWS)
        n+=len(rows)
        _check(n<=MAX_ROWS)
        result[id]=rows
    _check(bool(result))
    return result,n


def _weights(data):
    output={}
    for row in _arr(data,MAX_STRATA):
        _dict(row,("stratum_id","weight"))
        id=_id(row["stratum_id"])
        value=row["weight"]
        _check(id not in output and type(value) is int and 0<=value<=MAX_WEIGHT)
        output[id]=value
    _check(sum(output.values())>0)
    return output


def _profile(rows,columns):
    actual=report(rows,columns)
    counts=actual["column_counts"]
    for row in counts:
        if (row["denominator"]!=len(rows)
                or row["absent"]+row["null"]+row["observed"]!=len(rows)
                or row["unobserved"]!=row["absent"]+row["null"]):
            raise RuntimeError("L06 per-column conservation failed")
    return {"rows":len(rows),"column_counts":counts,
            "source_report_sha256":_sha(actual)}


def _ratio(n,d):
    return Fraction(n,d) if d else None


def _display(value):
    return None if value is None else {"numerator":value.numerator,"denominator":value.denominator}


def _direction(b,a):
    return "unavailable" if b is None or a is None else "increased" if a>b else "decreased" if a<b else "unchanged"


def _pair(b,a):
    return {"before":_display(b),"after":_display(a),"direction":_direction(b,a)}


def audit(columns,before,after,weights):
    """Apply pinned L06 per supplied stratum, then exact count/weight aggregation."""
    b,bn=_sides(before);a,an=_sides(after);w=_weights(weights)
    _check(set(b)==set(a)==set(w))
    # L06 validates column names/uniqueness and all scalar rows, including zero-weight strata.
    total=sum(w.values())
    unavailable=[];zero=[];strata=[]
    for id in sorted(w):
        left,right=_profile(b[id],columns),_profile(a[id],columns)
        if w[id]==0:
            zero.append(id)
        elif not left["rows"] or not right["rows"]:
            unavailable.append({"stratum_id":id,"before_empty":not bool(left["rows"]),
                                "after_empty":not bool(right["rows"])})
        strata.append({"stratum_id":id,"weight":w[id],"before":left,"after":right})
    available=not unavailable
    reports=[]
    pooled_conservation=True
    standard_conservation=True
    for idx,name in enumerate(columns):
        totals={label:{k:sum(s[label]["column_counts"][idx][k] for s in strata) for k in STATES}
                for label in ("before","after")}
        rates={label:{k:_ratio(totals[label][k],n) for k in STATES}
               for label,n in (("before",bn),("after",an))}
        standardized={label:{k:(sum(Fraction(s["weight"]*s[label]["column_counts"][idx][k],
                                              total*s[label]["rows"]) for s in strata if s["weight"]>0)
                                   if available else None) for k in STATES}
                      for label in ("before","after")}
        metrics={}
        for k in STATES:
            crude=_pair(rates["before"][k],rates["after"][k])
            std=_pair(standardized["before"][k],standardized["after"][k])
            directions={crude["direction"],std["direction"]}
            reversal=None if "unavailable" in directions else directions=={"increased","decreased"}
            metrics[k]={"pooled":crude,"standardized":std,"true_reversal":reversal}
        reports.append({"column":name,"pooled_counts":{
            "before":{"denominator":bn,**totals["before"]},
            "after":{"denominator":an,**totals["after"]}},"metrics":metrics})
        for label,n in (("before",bn),("after",an)):
            t=totals[label]
            pooled_conservation &= (t["absent"]+t["null"]+t["observed"]==n and
                                    t["unobserved"]==t["absent"]+t["null"])
            if available:
                z=standardized[label]
                standard_conservation &= (z["absent"]+z["null"]+z["observed"]==1
                                          and z["unobserved"]==z["absent"]+z["null"])
    conservation={
        "pooled_column_counts":bool(pooled_conservation),
        "stratum_rows":sum(s["before"]["rows"] for s in strata)==bn and sum(s["after"]["rows"] for s in strata)==an,
        "reference_weight_total":sum(s["weight"] for s in strata)==total,
    }
    # Do not label an unavailable standardization as having passed a rate check.
    if available:
        conservation["standardized_rate_partition"]=bool(standard_conservation)
    if not all(conservation.values()):
        raise RuntimeError("stratum conservation invariant failed")
    return {"schema":"pocket.lattice.l06-b.stratum_standardized_missingness.v1",
            "scope":"supplied_synthetic_snapshots_only","observation_only":True,
            "causal_effect_verified":False,"source_completeness_verified":False,
            "statistical_significance_verified":False,
            "rows_before":bn,"rows_after":an,"reference_total_weight":total,
            "standardization_available":available,"unavailable_positive_weight_strata":unavailable,
            "zero_weight_strata":zero,"strata":strata,"columns":reports,"conservation":conservation}


def _object(pairs):
    obj={}
    for k,v in pairs:
        _check(k not in obj)
        obj[k]=v
    return obj


def _integer(token):
    _check(len(token)<=17)
    v=int(token)
    _check(abs(v)<=MAX_INTEGER)
    return v


def _float(token):
    _check(len(token)<=512)
    v=float(token)
    _check(math.isfinite(v))
    return v


def _reject(_):
    raise ValueError("invalid JSON number")


def run(raw):
    _check(type(raw) is bytes and len(raw)<=MAX_BYTES)
    obj=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                   parse_int=_integer,parse_float=_float,parse_constant=_reject)
    _dict(obj,FIELDS)
    return audit(**obj)


def main():
    try:
        payload=_stable(run(sys.stdin.buffer.read(MAX_BYTES+1)))
        _check(len(payload)<=MAX_OUTPUT_BYTES)
    except (ValueError,RecursionError,OverflowError,TypeError):
        print(ERROR,file=sys.stderr)
        return 2
    sys.stdout.buffer.write(payload+b"\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
