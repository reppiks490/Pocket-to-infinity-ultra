"""L16-B: reversible custody of exact supplied JSONL bytes (not encryption)."""
import base64,binascii,hashlib,json,math,re,sys
from pathlib import Path
PIN="7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"
PARENT_ZIP_SHA256="db58707b06e4d0edb7833baae53409119d89a1f1e0c4098beffbdb782d371a64"
if hashlib.sha256((Path(__file__).resolve().parents[1]/"quarantine.py").read_bytes()).hexdigest()!=PIN:
    raise ValueError("reviewed_dependency_mismatch")
from portable_lattice.l16.quarantine import quarantine,MAX_INPUT_BYTES as MAX_SOURCE_BYTES,MAX_LINES
MAX_INPUT_BYTES=16*1024*1024
SCHEMA="pocket-lattice-l16-custody-v1"
HEX=re.compile(r"[0-9a-f]{64}\Z")

def _keys(v,names):
    if type(v) is not dict or set(v)!=names:raise ValueError("invalid_schema")
def _sha(raw):return hashlib.sha256(raw).hexdigest()
def _b64(raw):return base64.b64encode(raw).decode("ascii")
def _decode(text,limit):
    if type(text) is not str or len(text)>4*((limit+2)//3):raise ValueError("invalid_base64")
    try:raw=base64.b64decode(text,validate=True)
    except (ValueError,binascii.Error):raise ValueError("invalid_base64") from None
    if len(raw)>limit or _b64(raw)!=text:raise ValueError("noncanonical_base64")
    return raw
def _digest(v):
    if type(v) is not str or not HEX.fullmatch(v):raise ValueError("invalid_digest")
def _same(a,b):
    """Strict, bounded structural equality: recurse only down the rederived receipt."""
    if type(a) is not type(b):return False
    if type(a) is dict:
        return len(a)==len(b) and a.keys()==b.keys() and all(_same(a[k],b[k]) for k in a)
    if type(a) is list:
        return len(a)==len(b) and all(_same(x,y) for x,y in zip(a,b))
    if type(a) is float:return a.hex()==b.hex()
    return a==b
def _classes(receipt):
    return {**{x["line"]:"accepted" for x in receipt["accepted"]},
            **{x["line"]:"rejected" for x in receipt["rejected"]}}
def split(raw:bytes)->dict:
    if type(raw) is not bytes or len(raw)>MAX_SOURCE_BYTES:raise ValueError("invalid_source")
    receipt=quarantine(raw);classes=_classes(receipt);lines=[];start=0
    for i in range(1,receipt["counts"]["lines"]+1):
        sep=raw.find(b"\n",start);end=len(raw) if sep==-1 else sep+1
        part=raw[start:end];start=end
        lines.append({"ordinal":i,"length":len(part),"sha256":_sha(part),"classification":classes[i],"base64":_b64(part)})
    return {"schema":SCHEMA,"reviewed_parent_sha256":PIN,"parent_zip_sha256":PARENT_ZIP_SHA256,
            "source_sha256":_sha(raw),"source_length":len(raw),"receipt":receipt,"lines":lines}
def restore(inventory:dict)->bytes:
    _keys(inventory,{"schema","reviewed_parent_sha256","parent_zip_sha256","source_sha256","source_length","receipt","lines"})
    if inventory["schema"]!=SCHEMA or inventory["reviewed_parent_sha256"]!=PIN or inventory["parent_zip_sha256"]!=PARENT_ZIP_SHA256:
        raise ValueError("invalid_source_pin")
    _digest(inventory["source_sha256"]);size=inventory["source_length"]
    if type(size) is not int or not 0<=size<=MAX_SOURCE_BYTES:raise ValueError("invalid_source_length")
    lines=inventory["lines"]
    if type(lines) is not list or len(lines)>MAX_LINES:raise ValueError("invalid_lines")
    parts=[];total=0
    for i,line in enumerate(lines,1):
        _keys(line,{"ordinal","length","sha256","classification","base64"})
        if type(line["ordinal"]) is not int or line["ordinal"]!=i:raise ValueError("invalid_ordinal")
        n=line["length"]
        if type(n) is not int or not 1<=n<=size-total:raise ValueError("invalid_line_length")
        _digest(line["sha256"])
        if line["classification"] not in ("accepted","rejected"):raise ValueError("invalid_classification")
        part=_decode(line["base64"],n)
        if len(part)!=n or _sha(part)!=line["sha256"]:raise ValueError("line_integrity_failure")
        if b"\n" in part[:-1] or (i<len(lines) and not part.endswith(b"\n")):raise ValueError("invalid_segmentation")
        parts.append(part);total+=n
    raw=b"".join(parts)
    if total!=size or _sha(raw)!=inventory["source_sha256"]:raise ValueError("source_integrity_failure")
    receipt=quarantine(raw)
    if not _same(receipt,inventory["receipt"]):raise ValueError("quarantine_receipt_mismatch")
    classes=_classes(receipt)
    if len(lines)!=len(classes) or any(classes.get(line["ordinal"])!=line["classification"] for line in lines):
        raise ValueError("classification_mismatch")
    return raw
def _unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate_json_key")
        d[k]=v
    return d
def _int(s):
    if len(s)>513:raise ValueError("integer_too_long")
    return int(s)
def _float(s):
    if len(s)>512:raise ValueError("real_too_long")
    v=float(s)
    if not math.isfinite(v):raise ValueError("nonfinite")
    return v
def _constant(_):raise ValueError("nonfinite")
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:raise ValueError("input_too_large")
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_unique,parse_int=_int,parse_float=_float,parse_constant=_constant)
        if type(req) is not dict:raise ValueError("invalid_schema")
        if req.get("operation")=="split":
            _keys(req,{"operation","source_base64"})
            result=split(_decode(req["source_base64"],MAX_SOURCE_BYTES))
        elif req.get("operation")=="restore":
            _keys(req,{"operation","inventory"});restored=restore(req["inventory"])
            result={"source_base64":_b64(restored),"source_sha256":_sha(restored),"source_length":len(restored)}
        else:raise ValueError("invalid_operation")
    except (ValueError,RecursionError,UnicodeError):
        result={"error":"invalid_custody_request"};code=2
    else:code=0
    print(json.dumps(result,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False));return code
if __name__=="__main__":raise SystemExit(main())

