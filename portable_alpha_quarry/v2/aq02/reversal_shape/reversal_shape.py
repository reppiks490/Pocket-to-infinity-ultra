"""Conservative connected reversal-shape evidence; never authenticates chart origin."""
import argparse
import csv
import hashlib
import io
import json
from decimal import Decimal, localcontext
from pathlib import Path
import sys

PIN="7bed662bf213713ad81393cc87f10bf79e31b85ab4931162e03295288d421d93"
MAX_BYTES=1_048_576
MAX_EXAMPLES=40

class Refusal(ValueError):
    def __init__(self,code,row=None):
        super().__init__(code)
        self.code,self.row=code,row

def load_chart():
    try:
        with Path(__file__).resolve().with_name("chart_pinned.py").open("rb") as f:
            raw=f.read(65537)
    except OSError:
        raise Refusal("chart_pin") from None
    if hashlib.sha256(raw).hexdigest()!=PIN:
        raise Refusal("chart_pin")
    ns={"__name__":"chart_pinned"}
    exec(compile(raw,"chart_pinned.py","exec"),ns) # reviewed pinned first-party bytes only
    return ns

def audit(data,unit,reversal_points=None):
    chart=load_chart()
    try:
        baseline=chart["audit_csv"](data,unit)
        threshold=None
        if reversal_points is not None:
            if not isinstance(reversal_points,str):
                raise Refusal("threshold")
            try:
                threshold=chart["price"](reversal_points,None)
            except chart["Refusal"]:
                raise Refusal("threshold") from None
            if threshold<=0:
                raise Refusal("threshold")
        # The original already validated size, headers, row counts, UTF-8,
        # timestamps, price schema, OHLC range and optional reference columns.
        # Parse only the exact validated bytes; no reorder or rounding.
        reader=csv.reader(io.StringIO(data.decode("utf-8-sig"),newline=""),strict=True)
        head=next(reader)
        names=[chart["label"](n) for n in head]
        indexes=[names.index(n) for n in ("open","high","low","close")]
        rows=[chart["row_ohlc"](row,indexes,i) for i,row in enumerate(reader,2)]
    except chart["Refusal"] as exc:
        raise Refusal(exc.code,exc.row) from None
    n=len(rows);ts=baseline["timestamps"]
    with localcontext() as ctx:
        ctx.prec=64
        signed=[c-o for o,h,l,c in rows]
        mag=[abs(v) for v in signed]
        sizes=set(x for x in mag if x!=0)
        adjacent=sum(b[0]==a[3] for a,b in zip(rows,rows[1:]))
        reversal=sum(a*b<0 for a,b in zip(signed,signed[1:]))
        continuation=sum(a*b>0 for a,b in zip(signed,signed[1:]))
        zero=sum(x==0 for x in signed)
        envelopes=sum(h==max(o,c) and l==min(o,c) for o,h,l,c in rows)
        complete=(n>=5 and not zero and adjacent==n-1 and reversal==n-1
                  and len(sizes)>=2 and ts["negative_transitions"]==0)
        evidence={"testable_transitions":n-1,"adjacent_open_matches":adjacent,
                  "direction_reversals":reversal,"direction_continuations":continuation,
                  "zero_body_rows":zero,"distinct_nonzero_body_sizes":len(sizes),
                  "min_nonzero_body":format(min(sizes),"f") if sizes else None,
                  "max_nonzero_body":format(max(sizes),"f") if sizes else None,
                  "endpoint_envelope_rows":envelopes,"connected_alternating_variable_body_consistent":complete}
        diag=None
        if threshold is not None:
            # Hypothetical interior reversal-legs only. Endpoints may be clipped.
            # Not evidence that the exporter used this setting.
            interior=mag[1:-1]
            below=[i+3 for i,x in enumerate(interior) if x<threshold]
            diag={"declared_points":format(threshold,"f"),"interior_tested":len(interior),
                  "interior_meets":len(interior)-len(below),"interior_below":len(below),
                  "interior_below_rows":below[:MAX_EXAMPLES],"interior_below_rows_omitted":max(0,len(below)-MAX_EXAMPLES),
                  "interior_consistent":not below if interior else None,
                  "terminal_below":mag[-1]<threshold,"first_below":mag[0]<threshold,
                  "applicable_to_full_shape":complete,"settings_verified":False}
        contradictory=baseline["brick"]["consistent"] or baseline["ha"]["open_recurrence_consistent"]
        if not complete or contradictory:
            classification="ambiguous"
        elif diag and not diag["interior_consistent"]:
            classification="connected_shape_threshold_inconsistent"
        else:
            classification="connected_alternating_variable_body_candidate"
    return {"rows":n,"classification":classification,"shape":evidence,
            "threshold":diag,"timestamp_context":ts,
            "baseline_classification":baseline["classification"],
            "baseline_fixed_brick_consistent":baseline["brick"]["consistent"],
            "baseline_ha_open_consistent":baseline["ha"]["open_recurrence_consistent"],
            "chart_parser_sha256":PIN,"origin_verified":False,"actual_market_price_verified":False,
            "raw_tape_reconstructed":False,
            "scope":"Kagi-like connected alternating variable body structure is only a candidate; ordinary bars, other synthetic charts and clipped segments can resemble it; no chart origin, setting, source or tape authentication"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--timestamp-unit",choices=("iso","seconds","milliseconds"),required=True)
    p.add_argument("--reversal-points")
    args=p.parse_args()
    try:
        out=audit(sys.stdin.buffer.read(MAX_BYTES+1),args.timestamp_unit,args.reversal_points)
        code=0
    except Refusal as e:
        out={"error":e.code}
        if e.row is not None:out["row"]=e.row
        code=2
    print(json.dumps(out,sort_keys=True,allow_nan=False,separators=(",",":")))
    return code

if __name__=="__main__":sys.exit(main())
