"""AQ03 V3: verify independent complete CSV parts using fixed ordered framing."""
import csv
import hashlib
import json
import pathlib
import re
import sys
import types

SCANNER_SHA = "2201696447b9d0ebb255f3c72ca5aaf0168bb1c7906937836d389c01d8689e14"
SCANNER_COMMIT = "9f03f870f02a94baad9d2fe17551c56dd4c88e84"
MAX_HEADER_BYTES=65536
MAX_FRAME_BYTES=256
MAX_PART_BYTES=33554432
MAX_TOTAL_BYTES=268435456
MAX_PARTS=128
FIELDS=("rows","width_mismatch","numeric_cells","missing","nonfinite","invalid_numeric",
        "parse_anomalies","encoding_anomalies","limit_anomalies")
SHA=re.compile("[0-9a-f]{64}")
class Invalid(ValueError):
    pass
def compact(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode("ascii")
def unique_pairs(pairs):
    out={}
    for key,value in pairs:
        if key in out: raise Invalid("duplicate key")
        out[key]=value
    return out
def json_line(raw,limit):
    if not raw.endswith(b"\n") or len(raw)>limit:
        raise Invalid("unterminated or oversize line")
    def no_constant(x): raise Invalid("invalid constant")
    try: return json.loads(raw.decode("utf-8"),object_pairs_hook=unique_pairs,parse_constant=no_constant)
    except (ValueError,RecursionError): raise Invalid("invalid JSON") from None
def keys(obj,expected):
    return type(obj) is dict and set(obj)==set(expected)
def integer(v,a,b):
    return type(v) is int and a<=v<=b
def labels(v,allow_empty=False):
    return (type(v) is list and (allow_empty or bool(v)) and len(v)<=1024
            and all(type(x) is str and 0<len(x)<=1024 and not any(0xD800<=ord(c)<=0xDFFF for c in x) for x in v)
            and len(set(v))==len(v))
def manifest(raw):
    obj=json_line(raw,MAX_HEADER_BYTES)
    if not keys(obj,("schema","header","numeric","chunk_rows","parts")) or obj["schema"]!="AQ03-V3-parts-1":
        raise Invalid("manifest keys")
    if not labels(obj["header"]) or not labels(obj["numeric"],True) or not set(obj["numeric"])<=set(obj["header"]):
        raise Invalid("header or numeric policy")
    if not integer(obj["chunk_rows"],1,1000000) or type(obj["parts"]) is not list or not 1<=len(obj["parts"])<=MAX_PARTS:
        raise Invalid("manifest bounds")
    total=0
    for i,part in enumerate(obj["parts"],1):
        if (not keys(part,("ordinal","bytes","sha256")) or not integer(part["ordinal"],i,i)
            or not integer(part["bytes"],1,MAX_PART_BYTES) or type(part["sha256"]) is not str
            or SHA.fullmatch(part["sha256"]) is None):
            raise Invalid("invalid part declaration")
        total+=part["bytes"]
    if total>MAX_TOTAL_BYTES: raise Invalid("total bytes")
    return obj
def scanner():
    # Fixed adjacent, reviewed scanner only. Verify exact bytes before executing.
    raw=pathlib.Path(__file__).with_name("pinned_csvqa.py").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SCANNER_SHA:
        raise Invalid("scanner pin mismatch")
    m=types.ModuleType("exact_aq03")
    exec(compile(raw,"<pinned-aq03-csvqa>","exec"),m.__dict__)
    csv.field_size_limit(m.MAX_RECORD_BYTES)
    return m
class Frame:
    """Parser must never consume framing metadata past declared raw part length."""
    def __init__(self,stream,length):
        self.stream=stream; self.remaining=length; self.count=0; self.sha=hashlib.sha256()
    def _update(self,b):
        self.count+=len(b); self.remaining-=len(b); self.sha.update(b); return b
    def readline(self,n):
        if not self.remaining: return b""
        return self._update(self.stream.readline(min(n,self.remaining)))
    def drain(self):
        while self.remaining:
            if not self._update(self.stream.read(min(self.remaining,65536))): return
def verify(stream):
    out={"schema":"AQ03-V3-parts-receipt-1","complete":False,"reason":None,
         "manifest_sha256":None,"scanner_sha256":SCANNER_SHA,"scanner_commit":SCANNER_COMMIT,
         "parts":[],"joined":None}
    def fail(reason):
        out["reason"]=reason
        return out
    try:
        raw=stream.readline(MAX_HEADER_BYTES+1)
        m=manifest(raw)
        out["manifest_sha256"]=hashlib.sha256(raw).hexdigest()
    except (Invalid,OSError):
        return fail("manifest_invalid")
    try: s=scanner()
    except (OSError,Invalid): return fail("scanner_integrity")
    want_header=hashlib.sha256(json.dumps(m["header"],ensure_ascii=True,separators=(",",":")).encode()).hexdigest()
    total={k:0 for k in FIELDS}; total.update(bytes=0,parts=0)
    try:
        for spec in m["parts"]:
            frame_line=stream.readline(MAX_FRAME_BYTES+1)
            if not frame_line: return fail("missing_part")
            try: fr=json_line(frame_line,MAX_FRAME_BYTES)
            except Invalid: return fail("frame_invalid")
            if not keys(fr,("ordinal","bytes")) or not integer(fr["ordinal"],1,MAX_PARTS) or not integer(fr["bytes"],1,MAX_PART_BYTES):
                return fail("frame_invalid")
            if fr["ordinal"]!=spec["ordinal"]: return fail("unexpected_ordinal")
            if fr["bytes"]!=spec["bytes"]: return fail("frame_length_mismatch")
            part=Frame(stream,fr["bytes"]); logical=hashlib.sha256(); summary=None
            def emit(record):
                nonlocal summary
                if record["type"]=="chunk":
                    logical.update(compact(record)+b"\n")
                else:
                    summary=record
            rc=s.audit(part,m["numeric"],m["chunk_rows"],emit)
            part.drain()  # only declared frame; never infer rows after scanner failure
            receipt={"ordinal":fr["ordinal"],"expected_bytes":spec["bytes"],"raw_bytes":part.count,
                     "raw_sha256":part.sha.hexdigest(),"raw_complete":part.remaining==0,
                     "logical_chunks_sha256":logical.hexdigest(),"logical":summary,"accepted":False}
            out["parts"].append(receipt)
            if part.remaining: return fail("truncated_part")
            if receipt["raw_sha256"]!=spec["sha256"]: return fail("raw_digest_mismatch")
            if rc or not summary or not summary["complete"]: return fail("logical_incomplete")
            if summary["header_sha256"]!=want_header: return fail("header_mismatch")
            if summary["bytes_read"]!=part.count: return fail("logical_byte_mismatch")
            receipt["accepted"]=True
            for k in FIELDS: total[k]+=summary[k]
            total["bytes"]+=part.count; total["parts"]+=1
        if stream.read(1): return fail("trailing_bytes")
    except OSError:
        return fail("io_error")
    out["complete"]=True; out["joined"]=total
    return out
def main():
    result=verify(sys.stdin.buffer)
    sys.stdout.buffer.write(compact(result)+b"\n")
    return 0 if result["complete"] else 2
if __name__=="__main__":
    sys.exit(main())
