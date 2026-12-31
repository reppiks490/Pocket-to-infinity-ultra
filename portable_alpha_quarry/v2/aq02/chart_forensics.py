"""Bounded local chart-export evidence audit (not market data verification)."""
import argparse
import csv
import datetime as dt
import io
import json
import re
import sys
from collections import Counter
from decimal import Decimal, localcontext

MAX_BYTES=1_048_576
MAX_ROWS=10_000
MAX_COLS=128
PRICE=re.compile(r"[+-]?[0-9]{1,18}(?:\.[0-9]{1,12})?")
ISO=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})")
EPOCH=dt.datetime(1970,1,1,tzinfo=dt.timezone.utc)
OHLC=("open","high","low","close")
PROFILE={"mp poc","mp vah","mp val","poc","vah","val","volume profile poc","volume profile vah","volume profile val","session profile","session poc","session vah","session val"}
FOOTPRINT={"footprint","volume footprint","bid","ask","delta","bid volume","ask volume","buy volume","sell volume","volume delta","footprint price","price level","imbalance","bid ask delta"}

class Refusal(ValueError):
    def __init__(self,code,row=None):
        super().__init__(code)
        self.code,self.row=code,row

def label(value):
    return " ".join(value.strip().lower().replace("_"," ").split())

def price(value,row):
    v=value.strip()
    if not PRICE.fullmatch(v):
        raise Refusal("price",row)
    return Decimal(v)

def timestamp(value,unit,row):
    v=value.strip()
    try:
        if unit=="iso":
            if not ISO.fullmatch(v) or (not v.endswith("Z") and (int(v[-5:-3])>23 or int(v[-2:])>59)):
                raise ValueError()
            t=dt.datetime.fromisoformat(v.replace("Z","+00:00"))
            diff=t-EPOCH
            return (diff.days*86400+diff.seconds)*1_000_000+diff.microseconds
        if unit not in ("seconds","milliseconds") or not re.fullmatch(r"-?[0-9]{1,15}(?:\.[0-9]{1,6})?",v):
            raise ValueError()
        n=Decimal(v)*(1_000_000 if unit=="seconds" else 1000)
        if n!=n.to_integral_value() or not -(2**63)<=n<2**63:
            raise ValueError()
        return int(n)
    except (ValueError,OverflowError):
        raise Refusal("timestamp",row) from None

def decimal_str(x):
    return format(x,"f")

def row_ohlc(row,indexes,rownum):
    p=tuple(price(row[i],rownum) for i in indexes)
    o,h,l,c=p
    if h<max(o,c) or l>min(o,c) or h<l:
        raise Refusal("ohlc_range",rownum)
    return p

def audit_csv(data,unit):
    """Audit UTF-8 bytes, with explicit timestamp unit; no row values in report."""
    if not isinstance(data,bytes) or len(data)>MAX_BYTES:
        raise Refusal("input_limit")
    if unit not in ("iso","seconds","milliseconds"):
        raise Refusal("timestamp_unit")
    try:
        text=data.decode("utf-8-sig")
    except UnicodeError:
        raise Refusal("encoding") from None
    if "\x00" in text:
        raise Refusal("csv")
    reader=csv.reader(io.StringIO(text,newline=""),strict=True)
    try:
        head=next(reader,None)
        if not head or len(head)>MAX_COLS:
            raise Refusal("headers")
        names=[label(n) for n in head]
        if any(not n or len(n)>128 for n in names) or len(set(names))!=len(names):
            raise Refusal("headers")
        time_names=set(names)&{"time","timestamp"}
        if len(time_names)!=1 or not set(OHLC)<=set(names):
            raise Refusal("headers")
        refs={"raw "+x for x in OHLC}
        seen_refs=refs&set(names)
        if seen_refs and seen_refs!=refs:
            raise Refusal("headers")
        base_indexes=[names.index(x) for x in OHLC]
        raw_indexes=[names.index("raw "+x) for x in OHLC] if seen_refs else None
        tindex=names.index(next(iter(time_names)))
        groups={"profile":{n:{"blank":0,"nonblank":0} for n in names if n in PROFILE},
                "footprint":{n:{"blank":0,"nonblank":0} for n in names if n in FOOTPRINT}}
        count_indexes=[(names.index(n),counts) for g in groups.values() for n,counts in g.items()]
        timestamps=[]; values=[]; raw=[]
        with localcontext() as ctx:
            ctx.prec=64
            for rownum,row in enumerate(reader,2):
                if len(values)>=MAX_ROWS:
                    raise Refusal("row_limit")
                if len(row)!=len(head):
                    raise Refusal("row_width",rownum)
                if any(len(v)>65536 for v in row):
                    raise Refusal("field_limit",rownum)
                timestamps.append(timestamp(row[tindex],unit,rownum))
                values.append(row_ohlc(row,base_indexes,rownum))
                if raw_indexes is not None:
                    raw.append(row_ohlc(row,raw_indexes,rownum))
                for i,c in count_indexes:
                    c["nonblank" if row[i].strip() else "blank"]+=1
            if not values:
                raise Refusal("empty")
            return evidence(timestamps,values,raw,groups,unit)
    except csv.Error:
        raise Refusal("csv",reader.line_num) from None

def evidence(times,values,raw,groups,unit):
    n=len(values); transitions=n-1
    diffs=[b-a for a,b in zip(times,times[1:])]
    freq=Counter(d for d in diffs if d>0)
    ranked=sorted(freq.items(),key=lambda p:(-p[1],p[0]))
    mode=ranked[0][0] if ranked and (len(ranked)==1 or ranked[0][1]>ranked[1][1]) else None
    regular=bool(diffs and all(d==diffs[0] and d>0 for d in diffs))
    negative=sum(d<0 for d in diffs)
    dup=n-len(set(times))
    ts={"unit":unit,"regular":regular,"cadence_us":diffs[0] if regular else None,
        "positive_mode_us":mode,"positive_mode_count":freq.get(mode,0),
        "positive_distinct_deltas":len(freq),"duplicate_observations":dup,
        "zero_transitions":sum(d==0 for d in diffs),"negative_transitions":negative}
    bodies=[c-o for o,h,l,c in values]
    fixed=all(abs(x)==abs(bodies[0]) and x!=0 for x in bodies)
    continuations=reversals=0
    for i in range(1,n):
        prior_o,_,_,prior_c=values[i-1]
        o,_,_,c=values[i]
        if bodies[i-1]*bodies[i]>0 and o==prior_c and abs(bodies[i])==abs(bodies[i-1]):
            continuations+=1
        elif bodies[i-1]*bodies[i]<0 and o==prior_o and abs(bodies[i])==abs(bodies[i-1]):
            reversals+=1
    brick_ok=transitions>=3 and fixed and continuations+reversals==transitions and negative==0
    brick={"fixed_nonzero_body":fixed,"body_size":decimal_str(abs(bodies[0])) if fixed else None,
           "continuations":continuations,"reversals":reversals,"testable_transitions":transitions,
           "consistent":brick_ok}
    ha_matches=sum(o==(p[0]+p[3])/2 for p,(o,h,l,c) in zip(values,values[1:]))
    informative=sum(x!=0 for x in bodies[:-1])
    ha_ok=transitions>=3 and informative>=2 and ha_matches==transitions and negative==0 and dup==0
    ref_matches=None
    if raw:
        ref_matches=sum(c==(ro+rh+rl+rc)/4 and h==max(rh,o,c) and l==min(rl,o,c)
                        for (o,h,l,c),(ro,rh,rl,rc) in zip(values,raw))
    ref_ok=ha_ok and ref_matches==n
    ha={"testable_transitions":transitions,"informative_transitions":informative,"open_recurrence_matches":ha_matches,
        "open_recurrence_consistent":ha_ok,"reference_formula_matches":ref_matches,
        "reference_rows":n if raw else 0,"reference_consistent":ref_ok}
    if n<4 or negative or (raw and not ref_ok) or (brick_ok and ha_ok):
        classification="ambiguous"
    elif ref_ok:
        classification="ha_reference_consistent"
    elif ha_ok:
        classification="ha_open_recurrence_candidate"
    elif brick_ok:
        classification="fixed_brick_candidate"
    elif regular and not fixed and any(bodies):
        classification="regular_timestamp_ohlc_shape"
    else:
        classification="ambiguous"
    groups["profile_columns_present"]=bool(groups["profile"])
    groups["footprint_columns_present"]=bool(groups["footprint"])
    groups["profile_ladder_verified"]=False
    groups["footprint_ladder_verified"]=False
    return {"rows":n,"classification":classification,"timestamps":ts,"brick":brick,"ha":ha,
            "columns":groups,"genuine_market_prices_verified":False,"raw_tape_reconstructed":False,
            "scope":"exact structural evidence only; no source, assignment, provider or exchange verification"}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timestamp-unit",choices=("iso","seconds","milliseconds"),required=True)
    args=parser.parse_args()
    try:
        result=audit_csv(sys.stdin.buffer.read(MAX_BYTES+1),args.timestamp_unit)
        status=0
    except Refusal as exc:
        result={"error":exc.code}
        if exc.row is not None:
            result["row"]=exc.row
        status=2
    print(json.dumps(result,sort_keys=True,allow_nan=False,separators=(",",":")))
    return status

if __name__=="__main__": sys.exit(main())
