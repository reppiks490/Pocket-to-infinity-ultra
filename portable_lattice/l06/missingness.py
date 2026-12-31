"""Lattice L06 — bounded observed absence/null/co-occurrence report."""
import json
import math
import sys
from collections import Counter

MAX_BYTES=1_048_576
MAX_ROWS=1_000
MAX_COLUMNS=32
MAX_FIELDS=128
MAX_KEY_BYTES=128
MAX_TEXT_BYTES=4_096
MAX_INTEGER=(1<<53)-1
STATES=("MISSING","NULL","OBSERVED")


class InputError(ValueError):
    """A static input error that never echoes caller contents."""


def _text(value,limit,label):
    if type(value) is not str:
        raise InputError(label+" must be text")
    if len(value)>limit:
        raise InputError(label+" exceeds UTF-8 byte limit")
    try:
        size=len(value.encode("utf-8","strict"))
    except UnicodeError:
        raise InputError(label+" contains invalid Unicode") from None
    if size>limit:
        raise InputError(label+" exceeds UTF-8 byte limit")


def _scalar(value):
    if value is None or type(value) is bool:
        return
    if type(value) is int:
        if abs(value)>MAX_INTEGER:
            raise InputError("integer exceeds portable exact range")
        return
    if type(value) is float:
        if not math.isfinite(value):
            raise InputError("number must be finite")
        return
    if type(value) is str:
        _text(value,MAX_TEXT_BYTES,"text value")
        return
    raise InputError("nested or non-JSON scalar record value")


def _state(row,column):
    if column not in row:
        return "MISSING"
    if row[column] is None:
        return "NULL"
    return "OBSERVED"


def report(rows,columns):
    """Compare literal field presence for explicitly named ordered columns.

    'Missing' in pairwise co-occurrence means either absent or explicit
    null. The full matrix and breakdown retain the distinction.
    """
    if type(columns) is not list or not 1<=len(columns)<=MAX_COLUMNS:
        raise InputError("columns must contain 1 to 32 field names")
    for column in columns:
        _text(column,MAX_KEY_BYTES,"column name")
    if len(set(columns))!=len(columns):
        raise InputError("columns must be unique")
    if type(rows) is not list or len(rows)>MAX_ROWS:
        raise InputError("rows must be an array within the row limit")

    fields=set(columns)
    budget=MAX_BYTES
    patterns=Counter()
    for row in rows:
        if type(row) is not dict:
            raise InputError("each row must be an object")
        if len(row)>MAX_FIELDS:
            raise InputError("row exceeds field limit")
        for field,value in row.items():
            _text(field,MAX_KEY_BYTES,"field name")
            fields.add(field)
            if len(fields)>MAX_FIELDS:
                raise InputError("selected and observed fields exceed distinct field limit")
            _scalar(value)
        # Bound direct API input as well, including nonselected columns.
        budget-=len(json.dumps(row,sort_keys=True,ensure_ascii=False,
                               separators=(",",":"),allow_nan=False).encode("utf-8"))
        if budget<0:
            raise InputError("combined canonical row bytes exceed limit")
        patterns[tuple(_state(row,c) for c in columns)]+=1

    n=len(rows)
    totals=[]
    for i,c in enumerate(columns):
        state_counts={s:0 for s in STATES}
        for pattern,count in patterns.items():
            state_counts[pattern[i]]+=count
        absent,null,observed=(state_counts[s] for s in STATES)
        totals.append({"column":c,"denominator":n,"absent":absent,"null":null,
                       "observed":observed,"unobserved":absent+null})
    pairs=[]
    for i,left in enumerate(columns):
        for j in range(i+1,len(columns)):
            right=columns[j]
            matrix={s:{t:0 for t in STATES} for s in STATES}
            for pattern,count in patterns.items():
                matrix[pattern[i]][pattern[j]]+=count
            breakdown={"absent_absent":matrix["MISSING"]["MISSING"],
                       "absent_null":matrix["MISSING"]["NULL"],
                       "null_absent":matrix["NULL"]["MISSING"],
                       "null_null":matrix["NULL"]["NULL"]}
            joint=sum(breakdown.values())
            both_observed=matrix["OBSERVED"]["OBSERVED"]
            one=n-joint-both_observed
            pairs.append({"left":left,"right":right,"denominator":n,
                          "joint_missing":joint,"joint_missing_breakdown":breakdown,
                          "either_missing":joint+one,"exactly_one_missing":one,
                          "both_observed":both_observed,"states":matrix})

    return {"schema":"pocket.lattice.l06.missingness_cooccurrence.v1",
            "observation_only":True,"columns":list(columns),"row_count":n,
            "column_counts":totals,
            "patterns":[{"states":list(s),"count":n} for s,n in sorted(patterns.items())],
            "pairs":pairs}


def _object(pairs):
    data={}
    for key,value in pairs:
        if key in data:
            raise InputError("duplicate JSON object key")
        data[key]=value
    return data


def _integer(token):
    if len(token)>17:
        raise InputError("integer exceeds portable exact range")
    value=int(token)
    if abs(value)>MAX_INTEGER:
        raise InputError("integer exceeds portable exact range")
    return value


def _real(token):
    value=float(token)
    if not math.isfinite(value):
        raise InputError("number must be finite")
    return value


def _constant(_):
    raise InputError("number must be finite JSON")


def decode(raw):
    if type(raw) is not bytes or len(raw)>MAX_BYTES:
        raise InputError("input exceeds byte limit or is not bytes")
    try:
        data=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                        parse_int=_integer,parse_float=_real,parse_constant=_constant)
    except InputError:
        raise
    except (ValueError,UnicodeError,RecursionError,OverflowError):
        raise InputError("invalid JSON input") from None
    if type(data) is not dict or set(data)!={"rows","columns"}:
        raise InputError("input must contain exactly rows and columns")
    return data["rows"],data["columns"]


def main():
    try:
        result=report(*decode(sys.stdin.buffer.read(MAX_BYTES+1)))
        print(json.dumps(result,sort_keys=True,ensure_ascii=True,allow_nan=False))
    except InputError as exc:
        print("L06 input error: "+str(exc),file=sys.stderr)
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
