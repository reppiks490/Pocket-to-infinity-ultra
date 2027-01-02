"""L14 — lossless inert tokens and independently checked typed-table sidecar."""
import base64,binascii,hashlib,json,math,re,sys

MAX_COLUMNS=64
MAX_ROWS=1000
MAX_TEXT_BYTES=2048
MAX_TABLE_BYTES=2*1024*1024
MAX_TRANSPORT_BYTES=4*1024*1024
MAX_INPUT_BYTES=5*1024*1024
MAX_INTEGER_BITS=1024
PREFIX="L14_"
TOKEN=re.compile(r"L14_[A-Za-z0-9_-]+\Z")
DIGEST=re.compile(r"[a-f0-9]{64}\Z")
SCHEMA="l14-inert-table-v1"

def _hash(b):return hashlib.sha256(b).hexdigest()
def _canonical(value):
    return json.dumps(value,ensure_ascii=True,allow_nan=False,sort_keys=True,separators=(",",":")).encode("ascii")
def _keys(v,expected):
    if type(v) is not dict or set(v)!=expected:raise ValueError("invalid_schema")
def _cell(v):
    if type(v) is str:
        if len(v)>MAX_TEXT_BYTES:raise ValueError("text_too_large")
        try:
            if len(v.encode("utf-8","strict"))>MAX_TEXT_BYTES:raise ValueError("text_too_large")
        except UnicodeEncodeError:raise ValueError("invalid_unicode") from None
    elif type(v) is int:
        if v.bit_length()>MAX_INTEGER_BITS:raise ValueError("integer_too_large")
    elif type(v) is float:
        if not math.isfinite(v):raise ValueError("nonfinite")
    elif type(v) not in (bool,type(None)):
        raise ValueError("invalid_cell")
    return _canonical(v)
def _token(v):
    return PREFIX+base64.urlsafe_b64encode(_cell(v)).decode("ascii").rstrip("=")

def _strict_pairs(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate_json_key")
        d[k]=v
    return d
def _strict_int(token):
    if len(token)>312:raise ValueError("integer_too_large")
    return int(token)
def _strict_float(token):
    if len(token)>312:raise ValueError("number_too_long")
    f=float(token)
    if not math.isfinite(f):raise ValueError("nonfinite")
    return f
def _nonfinite(_):raise ValueError("nonfinite")
def _parse(raw):
    try:
        return json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_strict_pairs,
                          parse_int=_strict_int,parse_float=_strict_float,parse_constant=_nonfinite)
    except (UnicodeError,json.JSONDecodeError,RecursionError):raise ValueError("invalid_json") from None
def _untoken(s):
    if len(s)>MAX_TEXT_BYTES*8+32 or not TOKEN.fullmatch(s):raise ValueError("invalid_token")
    payload=s[len(PREFIX):]
    try:raw=base64.b64decode(payload+"="*(-len(payload)%4),altchars=b"-_",validate=True)
    except (ValueError,binascii.Error):raise ValueError("invalid_token") from None
    v=_parse(raw)
    if _token(v)!=s:raise ValueError("noncanonical_token")
    return v

def encode(table:dict)->dict:
    """Return an ASCII CSV and an independently hashable typed-table manifest."""
    _keys(table,{"headers","rows"})
    h,r=table["headers"],table["rows"]
    if type(h) is not list or not 1<=len(h)<=MAX_COLUMNS:raise ValueError("invalid_headers")
    if any(type(x) is not str for x in h) or len(set(h))!=len(h):raise ValueError("invalid_headers")
    if type(r) is not list or len(r)>MAX_ROWS:raise ValueError("invalid_rows")
    lines=[]
    table_budget=32
    transport_budget=0
    for row in (h,*r):
        if type(row) is not list or len(row)!=len(h):raise ValueError("invalid_row_shape")
        tokens=[]
        for v in row:
            raw=_cell(v)
            table_budget+=len(raw)+1
            if table_budget>MAX_TABLE_BYTES:raise ValueError("table_too_large")
            token=PREFIX+base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
            tokens.append(token)
            transport_budget+=len(token)+1
            if transport_budget>MAX_TRANSPORT_BYTES:raise ValueError("transport_too_large")
        table_budget+=2
        lines.append(",".join(tokens)+"\n")
    raw=_canonical(table)
    if len(raw)>MAX_TABLE_BYTES:raise ValueError("table_too_large")
    transport="".join(lines)
    return {"transport":transport,"manifest":{"schema":SCHEMA,"rows":len(r),"columns":len(h),
              "transport_sha256":_hash(transport.encode("ascii")),"table_sha256":_hash(raw)}}

def decode(transport:str,manifest:dict)->dict:
    """Reject a changed, noncanonical or shape-inconsistent transport."""
    _keys(manifest,{"schema","rows","columns","transport_sha256","table_sha256"})
    if manifest["schema"]!=SCHEMA:raise ValueError("invalid_manifest")
    nr,nc=manifest["rows"],manifest["columns"]
    if type(nr) is not int or type(nc) is not int or not 0<=nr<=MAX_ROWS or not 1<=nc<=MAX_COLUMNS:
        raise ValueError("invalid_manifest")
    for key in ("transport_sha256","table_sha256"):
        if type(manifest[key]) is not str or not DIGEST.fullmatch(manifest[key]):raise ValueError("invalid_manifest")
    if type(transport) is not str or len(transport)>MAX_TRANSPORT_BYTES:raise ValueError("invalid_transport")
    try:raw=transport.encode("ascii","strict")
    except UnicodeEncodeError:raise ValueError("invalid_transport") from None
    if _hash(raw)!=manifest["transport_sha256"]:raise ValueError("transport_digest_mismatch")
    if not transport.endswith("\n") or transport.count("\n")!=nr+1:raise ValueError("invalid_transport_shape")
    rows=[]
    for line in transport[:-1].split("\n"):
        if line.count(",")!=nc-1:raise ValueError("invalid_transport_shape")
        rows.append([_untoken(tok) for tok in line.split(",")])
    table={"headers":rows[0],"rows":rows[1:]}
    receipt=encode(table)
    if receipt["manifest"]["table_sha256"]!=manifest["table_sha256"]:raise ValueError("table_digest_mismatch")
    if receipt["transport"]!=transport or receipt["manifest"]!=manifest:raise ValueError("noncanonical_transport")
    return table

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT_BYTES+1)
        if len(raw)>MAX_INPUT_BYTES:raise ValueError("input_too_large")
        request=_parse(raw)
        if type(request) is not dict:raise ValueError("invalid_schema")
        op=request.get("operation")
        if op=="encode":
            _keys(request,{"operation","table"});r=encode(request["table"])
        elif op=="decode":
            _keys(request,{"operation","transport","manifest"});r=decode(request["transport"],request["manifest"])
        else:raise ValueError("invalid_operation")
    except ValueError as exc:r={"error":str(exc)};status=2
    else:status=0
    print(_canonical(r).decode("ascii"))
    return status

if __name__=="__main__":raise SystemExit(main())

