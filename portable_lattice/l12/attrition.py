"""L12 — bounded offline panel-wave observation and eligibility accounting."""
import json
import sys

MAX_WAVES=64
MAX_IDS=1000
MAX_ROWS=16000
MAX_INPUT_BYTES=2*1024*1024
MAX_LABEL_BYTES=128
STATES=("eligible_observed","eligible_missing","ineligible","unknown")
OBSERVED=STATES[0]


def _label(v):
    if type(v) is not str or not v.strip() or len(v)>MAX_LABEL_BYTES:
        raise ValueError("invalid_label")
    try:
        if len(v.encode("utf-8","strict"))>MAX_LABEL_BYTES:
            raise ValueError("invalid_label")
    except UnicodeEncodeError:
        raise ValueError("invalid_label") from None
    return v


def _schema(v,keys):
    if type(v) is not dict or set(v)!=keys:
        raise ValueError("invalid_schema")


def audit(spec:dict)->dict:
    """Audit explicitly declared wave order for the union of reported IDs."""
    _schema(spec,{"waves","records"})
    waves=spec["waves"]
    if type(waves) is not list or not 1<=len(waves)<=MAX_WAVES:
        raise ValueError("invalid_waves")
    order={}
    for idx,w in enumerate(waves):
        _label(w)
        if w in order:
            raise ValueError("duplicate_wave")
        order[w]=idx
    rows=spec["records"]
    if type(rows) is not list or len(rows)>MAX_ROWS:
        raise ValueError("invalid_records")
    records={}
    ids=set()
    for row in rows:
        _schema(row,{"id","wave","eligible","observed"})
        pid,w=_label(row["id"]),_label(row["wave"])
        if w not in order:
            raise ValueError("unknown_wave")
        e,o=row["eligible"],row["observed"]
        if type(e) is not bool or type(o) is not bool:
            raise ValueError("invalid_boolean")
        if o and not e:
            raise ValueError("observed_ineligible")
        key=pid,order[w]
        if key in records:
            raise ValueError("duplicate_record")
        records[key]=OBSERVED if o else STATES[1] if e else STATES[2]
        ids.add(pid)
        if len(ids)>MAX_IDS:
            raise ValueError("too_many_ids")
    ids=sorted(ids)
    prev={}
    last_observed={}
    summaries=[]
    transitions=[]
    for idx,w in enumerate(waves):
        current={}
        counts=dict.fromkeys(STATES,0)
        baseline,entrants,returns,exits=[],[],[],[]
        for pid in ids:
            state=records.get((pid,idx),STATES[3])
            current[pid]=state
            counts[state]+=1
            if state==OBSERVED:
                last=last_observed.get(pid)
                if last is None:
                    (baseline if idx==0 else entrants).append(pid)
                elif idx>last+1:
                    returns.append({"id":pid,"previous_observed_wave":waves[last],
                                    "gap":[{"wave":waves[j],"state":records.get((pid,j),STATES[3])}
                                           for j in range(last+1,idx)]})
                last_observed[pid]=idx
            elif prev.get(pid)==OBSERVED:
                exits.append({"id":pid,"to_state":state})
        eligible=counts[OBSERVED]+counts[STATES[1]]
        summaries.append({"wave":w,"counts":counts,"eligible_denominator":eligible,
                          "observed_fraction":{"numerator":counts[OBSERVED],"denominator":eligible},
                          "baseline_enrolled":baseline,"later_entrants":entrants,"returned":returns,
                          "observation_exits":exits})
        if idx:
            matrix={a:dict.fromkeys(STATES,0) for a in STATES}
            for pid in ids:
                matrix[prev[pid]][current[pid]]+=1
            transitions.append({"from_wave":waves[idx-1],"to_wave":w,"matrix":matrix})
        prev=current
    return {"counts":{"ids":len(ids),"reported_records":len(records),
                      "eligible_ever_observed":len(last_observed),
                      "never_observed":len(ids)-len(last_observed)},
            "waves":summaries,"transitions":transitions}


def _unique(pairs):
    d={}
    for key,v in pairs:
        if key in d:
            raise ValueError("duplicate_json_key")
        d[key]=v
    return d


def _number(_):
    raise ValueError("unexpected_number")


def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:
            raise ValueError("input_too_large")
        spec=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_unique,
                        parse_int=_number,parse_float=_number,parse_constant=_number)
        r=audit(spec)
    except (UnicodeError,RecursionError,json.JSONDecodeError):
        r={"error":"invalid_json"}
        status=2
    except ValueError as exc:
        r={"error":str(exc)}
        status=2
    else:
        status=0
    print(json.dumps(r,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")))
    return status


if __name__=="__main__":
    raise SystemExit(main())

