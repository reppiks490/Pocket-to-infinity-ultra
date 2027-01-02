"""L01-B: exact composable scalar schema-drift count receipts."""
import hashlib
import json
import math
import re
import sys

from portable_lattice.l01.schema_drift import compare

MAX_BYTES=2*1024*1024
MAX_OUTPUT_BYTES=4*1024*1024
MAX_ROWS=1000
MAX_FIELDS=128
MAX_CHUNKS=32
MAX_INTEGER=(1<<53)-1
RECEIPT_SCHEMA="pocket.lattice.l01-b.chunk.v1"
TYPE_NAMES={"boolean","integer","real","string"}
EMPTY="uncomparable_empty_snapshot"
DIGEST=re.compile(r"[a-f0-9]{64}")
ERROR='{"error":{"code":"INVALID_INPUT","message":"Expected a bounded schema chunk or consistent merge request."}}'


def _check(condition):
    if not condition:
        raise ValueError("invalid chunk or receipt")


def _stable(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,
                      separators=(",",":")).encode("ascii")


def _sha(value):
    return hashlib.sha256(_stable(value)).hexdigest()


def _text(value,limit=128,*,nonblank=False):
    _check(type(value) is str and len(value)<=limit and (not nonblank or bool(value.strip())))
    _check(len(value.encode("utf-8","strict"))<=limit)
    return value


def _count(value,maximum=MAX_ROWS):
    _check(type(value) is int and 0<=value<=maximum)
    return value


def _dict(value,keys):
    _check(type(value) is dict and set(value)==set(keys))
    return value


def _array(value,limit):
    _check(type(value) is list and len(value)<=limit)
    return value


def produce(chunk_id,before,after):
    """Profile a supplied pair of chunks into exact counts; no raw scalar values."""
    _text(chunk_id,nonblank=True)
    result=compare(before,after)
    body={"schema":RECEIPT_SCHEMA,"chunk_id":chunk_id,
          "input_sha256":_sha({"chunk_id":chunk_id,"before":before,"after":after}),
          "rows_before":result["rows_before"],"rows_after":result["rows_after"],
          "fields":[{k:f[k] for k in ("field","before","after")} for f in result["fields"]]}
    body["receipt_sha256"]=_sha(body)
    return body


def _profile(value,n):
    _dict(value,("present","absent","null","types","required_observed"))
    p,a,z=[_count(value[k]) for k in ("present","absent","null")]
    types=value["types"]
    _check(type(types) is dict and types.keys()<=TYPE_NAMES)
    for count in types.values():
        _check(_count(count)>0)
    _check(a+p==n and z+sum(types.values())==p)
    _check(value["required_observed"] is (p==n if n else None))
    return value


def _receipt(value):
    _dict(value,("schema","chunk_id","input_sha256","rows_before","rows_after","fields","receipt_sha256"))
    _check(value["schema"]==RECEIPT_SCHEMA)
    id=_text(value["chunk_id"],nonblank=True)
    for k in ("input_sha256","receipt_sha256"):
        _check(type(value[k]) is str and DIGEST.fullmatch(value[k]) is not None)
    _check(value["receipt_sha256"]==_sha({k:v for k,v in value.items() if k!="receipt_sha256"}))
    b,a=_count(value["rows_before"]),_count(value["rows_after"])
    fields={}
    for record in _array(value["fields"],MAX_FIELDS):
        _dict(record,("field","before","after"))
        key=_text(record["field"])
        _check(key not in fields)
        left,right=_profile(record["before"],b),_profile(record["after"],a)
        _check(left["present"]+right["present"]>0)
        fields[key]=(left,right)
    _check(list(fields)==sorted(fields))
    return id,b,a,fields


def _rate(before_n,before_total,after_n,after_total):
    if not before_total or not after_total:
        return EMPTY
    d=after_n*before_total-before_n*after_total
    return "increased" if d>0 else "decreased" if d<0 else "unchanged"


def _aggregate(profile,n):
    p=sum(profile.values())
    return {"present":p,"absent":n-p,"null":profile.get("null",0),
            "types":{k:profile[k] for k in sorted(profile) if k!="null" and profile[k]},
            "required_observed":p==n if n else None}


def merge(expected_chunk_ids,receipts):
    """Validate a declared complete list of receipts and compose sufficient statistics."""
    expected=[_text(k,nonblank=True) for k in _array(expected_chunk_ids,MAX_CHUNKS)]
    _check(bool(expected) and len(set(expected))==len(expected))
    grouped={};bn=an=0
    accum={}
    for r in _array(receipts,MAX_CHUNKS):
        id,b,a,fields=_receipt(r)
        _check(id not in grouped and id in expected)
        grouped[id]={"chunk_id":id,"input_sha256":r["input_sha256"],"receipt_sha256":r["receipt_sha256"]}
        bn+=b;an+=a
        _check(bn<=MAX_ROWS and an<=MAX_ROWS)
        for name,(left,right) in fields.items():
            x,y=accum.setdefault(name,({},{}))
            _check(len(accum)<=MAX_FIELDS)
            for side,source in ((x,left),(y,right)):
                if source["null"]:
                    side["null"]=side.get("null",0)+source["null"]
                for kind,count in source["types"].items():
                    side[kind]=side.get(kind,0)+count
    _check(set(grouped)==set(expected))
    comparable=bool(bn and an)
    fields=[]
    for name,(b,a) in sorted(accum.items()):
        left,right=_aggregate(b,bn),_aggregate(a,an)
        _profile(left,bn);_profile(right,an)
        ltypes,rtypes=set(left["types"]),set(right["types"])
        presence=(EMPTY if not comparable else "introduced" if not left["present"] else
                  "removed" if not right["present"] else "observed_on_both_sides")
        fields.append({"field":name,"before":left,"after":right,"presence_change":presence,
                       "types_added":sorted(rtypes-ltypes) if comparable else [],
                       "types_removed":sorted(ltypes-rtypes) if comparable else [],
                       "absent_rate_change":_rate(left["absent"],bn,right["absent"],an),
                       "null_rate_change":_rate(left["null"],bn,right["null"],an)})
    result={"schema":"pocket.lattice.l01.observed_schema_drift.v1","observation_only":True,
            "rows_before":bn,"rows_after":an,"comparison_available":comparable,"fields":fields}
    return {"schema":"pocket.lattice.l01-b.merged.v1","rows_before":bn,"rows_after":an,
            "declared_chunk_ids":sorted(expected),"source_receipts":[grouped[id] for id in sorted(grouped)],
            "declared_receipt_inventory_verified":True,"receipt_count_conservation_verified":True,
            "disjointness_verified":False,"source_completeness_verified":False,
            "receipt_authenticity_verified":False,"result":result,"result_sha256":_sha(result)}


def _object(pairs):
    value={}
    for k,v in pairs:
        _check(k not in value)
        value[k]=v
    return value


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
    value=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_object,
                     parse_int=_integer,parse_float=_float,parse_constant=_reject)
    _check(type(value) is dict)
    if value.get("operation")=="produce":
        _dict(value,("operation","chunk_id","before","after"))
        return produce(value["chunk_id"],value["before"],value["after"])
    if value.get("operation")=="merge":
        _dict(value,("operation","expected_chunk_ids","receipts"))
        return merge(value["expected_chunk_ids"],value["receipts"])
    raise ValueError("unknown operation")


def main():
    try:
        result=run(sys.stdin.buffer.read(MAX_BYTES+1))
        payload=_stable(result)
        _check(len(payload)<=MAX_OUTPUT_BYTES)
    except (ValueError,RecursionError,OverflowError,TypeError):
        print(ERROR,file=sys.stderr)
        return 2
    sys.stdout.buffer.write(payload+b"\n")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
