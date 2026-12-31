"""Lattice L10 — observed survey invitation and denominator reconciliation."""
import json
import re
import sys
from collections import Counter
from fractions import Fraction

MAX_BYTES=1_048_576
MAX_RECORDS=5_000
MAX_ID_BYTES=128
REASON_CODE=re.compile(r"[a-z][a-z0-9_]{0,63}")
ELIGIBILITY=("eligible","ineligible","unknown")
STATUSES=("none","partial","complete","excluded")
REQUIRED={"id","eligibility","invited","response_status"}
OPTIONAL={"exclusion_reason"}


class InputError(ValueError):
    """Static validation errors do not echo survey records."""


def _id(value):
    if type(value) is not str or len(value)>MAX_ID_BYTES or not value.strip():
        raise InputError("id must be nonblank text within byte limit")
    try:
        size=len(value.encode("utf-8","strict"))
    except UnicodeError:
        raise InputError("id contains invalid Unicode") from None
    if size>MAX_ID_BYTES:
        raise InputError("id exceeds UTF-8 byte limit")
    return value


def _counter():
    return {s:0 for s in STATUSES}


def _group():
    return {"records":0,"invited":0,"not_invited":0,
            "response_status_counts":_counter(),"invited_status_counts":_counter(),
            "exclusion_reason_counts":Counter()}


def _fraction(n,d):
    return {"numerator":n,"denominator":d,"ratio":str(Fraction(n,d)) if d else None}


def report(records):
    """Reconcile the caller's records, not a statistical estimate of a population."""
    if type(records) is not list or len(records)>MAX_RECORDS:
        raise InputError("records must be an array within record limit")
    seen=set()
    groups={e:_group() for e in ELIGIBILITY}
    reasons=Counter()
    total_status=_counter()
    total_invited=0
    for record in records:
        if (type(record) is not dict or not len(REQUIRED)<=len(record)<=len(REQUIRED)+len(OPTIONAL)
                or not REQUIRED<=set(record) or set(record)-REQUIRED-OPTIONAL):
            raise InputError("record must contain exact required fields and optional exclusion_reason")
        rid=_id(record["id"])
        if rid in seen:
            raise InputError("duplicate respondent id")
        seen.add(rid)
        e,s,invited=record["eligibility"],record["response_status"],record["invited"]
        if type(e) is not str or e not in ELIGIBILITY:
            raise InputError("unrecognized eligibility")
        if type(s) is not str or s not in STATUSES:
            raise InputError("unrecognized response status")
        if type(invited) is not bool:
            raise InputError("invited must be a JSON boolean")
        if not invited and s!="none":
            raise InputError("uninvited record cannot have a non-none response status")
        reason=record.get("exclusion_reason")
        if s=="excluded":
            if type(reason) is not str or len(reason)>64 or REASON_CODE.fullmatch(reason) is None:
                raise InputError("excluded response requires a lower snake-case reason code")
        elif reason is not None:
            raise InputError("exclusion_reason is permitted only for excluded status")

        group=groups[e]
        group["records"]+=1
        group["response_status_counts"][s]+=1
        total_status[s]+=1
        if invited:
            group["invited"]+=1
            total_invited+=1
            group["invited_status_counts"][s]+=1
        else:
            group["not_invited"]+=1
        if s=="excluded":
            group["exclusion_reason_counts"][reason]+=1
            reasons[reason]+=1

    for g in groups.values():
        g["exclusion_reason_counts"]=dict(sorted(g["exclusion_reason_counts"].items()))
    elig=groups["eligible"]
    n,inv=elig["records"],elig["invited"]
    complete=elig["invited_status_counts"]["complete"]
    partial=elig["invited_status_counts"]["partial"]
    excluded=elig["invited_status_counts"]["excluded"]
    nonexcluded=complete+partial
    return {"schema":"pocket.lattice.l10.survey_flow.v1","observation_only":True,
            "total_records":len(records),"total_invited":total_invited,
            "total_not_invited":len(records)-total_invited,
            "eligibility_counts":{e:g["records"] for e,g in groups.items()},
            "response_status_counts":total_status,"by_eligibility":groups,
            "exclusion_reason_counts":dict(sorted(reasons.items())),
            "fractions":{
                "eligible_invited":_fraction(inv,n),
                "eligible_complete":_fraction(complete,n),
                "invited_eligible_complete":_fraction(complete,inv),
                "eligible_nonexcluded_recorded_response":_fraction(nonexcluded,n),
                "invited_eligible_nonexcluded_recorded_response":_fraction(nonexcluded,inv),
                "invited_eligible_excluded":_fraction(excluded,inv),
            }}


def _object(pairs):
    data={}
    for key,value in pairs:
        if key in data:
            raise InputError("duplicate JSON object key")
        data[key]=value
    return data


def _no_number(_):
    raise InputError("numeric JSON values are not accepted in survey records")


def decode(raw):
    if type(raw) is not bytes or len(raw)>MAX_BYTES:
        raise InputError("input exceeds byte limit or is not bytes")
    try:
        data=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                        parse_int=_no_number,parse_float=_no_number,parse_constant=_no_number)
    except InputError:
        raise
    except (ValueError,UnicodeError,RecursionError,OverflowError):
        raise InputError("invalid JSON input") from None
    if type(data) is not dict or set(data)!={"records"}:
        raise InputError("input must contain exactly records")
    return data["records"]


def main():
    try:
        result=report(decode(sys.stdin.buffer.read(MAX_BYTES+1)))
        print(json.dumps(result,sort_keys=True,ensure_ascii=True,allow_nan=False))
    except InputError as exc:
        print("L10 input error: "+str(exc),file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
