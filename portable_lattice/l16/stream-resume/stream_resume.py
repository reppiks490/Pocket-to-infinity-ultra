"""L16-V3-B fixed exact prefix-rehash resume, supplied bytes only."""
from __future__ import annotations
import base64
import binascii
import builtins
import hashlib
import json
import pathlib
import sys
import types

ROOT_SHA="7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"
STREAM_SHA="9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d"
ROOT_BYTES=4694
STREAM_BYTES=6403
MAX_TOTAL_BYTES=16*1024*1024
MAX_CHUNK_BYTES=1024*1024
MAX_CHUNKS=1024
MAX_ENVELOPE_BYTES=24*1024*1024
MAX_RESULT_BYTES=8*1024*1024
_HEX=frozenset("0123456789abcdef")
_STREAM=None

def _verified_bytes(path,size,digest):
    try:
        if path.is_symlink():raise ValueError("Pinned dependency must be literal.")
        with path.open("rb") as f:raw=f.read(size+1)
    except OSError:raise ValueError("Pinned dependency unavailable.") from None
    if len(raw)!=size or hashlib.sha256(raw).hexdigest()!=digest:
        raise ValueError("Pinned dependency mismatch.")
    return raw

def _dependency(*,check_disk=False):
    """Verify both exact literal files before compiling either; no pyc or path lookup."""
    global _STREAM
    if _STREAM is not None and not check_disk:return _STREAM
    here=pathlib.Path(__file__).resolve().parent.parent
    root_path=here/"quarantine.py"
    stream_path=here/"chunk-stream"/"stream_quarantine.py"
    if stream_path.parent.is_symlink():raise ValueError("Pinned directory must be literal.")
    root_raw=_verified_bytes(root_path,ROOT_BYTES,ROOT_SHA)
    stream_raw=_verified_bytes(stream_path,STREAM_BYTES,STREAM_SHA)
    if _STREAM is None:
        root=types.ModuleType("_l16_exact_root")
        root.__file__=str(root_path)
        exec(compile(root_raw,str(root_path),"exec",dont_inherit=True),root.__dict__)
        stream=types.ModuleType("_l16_exact_stream")
        stream.__file__=str(stream_path)
        # The reviewed stream's single project import resolves exclusively to
        # the verified in-memory root. No global sys.modules insertion, no
        # caller-selected modules or paths, no project import search.
        def pinned_import(name,globals=None,locals=None,fromlist=(),level=0):
            if name=="portable_lattice.l16.quarantine" and level==0 and tuple(fromlist)==("MAX_LINE_BYTES","Rejected","_parse"):
                return root
            if level==0 and name in {"base64","binascii","hashlib","json","sys","__future__"}:
                return builtins.__import__(name,globals,locals,fromlist,level)
            raise ValueError("Unexpected pinned import.")
        stream.__dict__["__builtins__"]={**vars(builtins),"__import__":pinned_import}
        exec(compile(stream_raw,str(stream_path),"exec",dont_inherit=True),stream.__dict__)
        _STREAM=stream
    return _STREAM

def encode(value):
    return json.dumps(value,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")

def _sha(value):
    return hashlib.sha256(value).hexdigest()

def _keys(value,keys):
    if type(value) is not dict or set(value)!=keys:raise ValueError("Invalid envelope.")

def _int(value,lo,hi):
    if type(value) is not int or not lo<=value<=hi:raise ValueError("Invalid integer.")
    return value

def _digest(value):
    if type(value) is not str or len(value)!=64 or any(c not in _HEX for c in value):
        raise ValueError("Invalid digest.")
    return value

def _consume(scanner,chunks,offset,n,expected):
    """Validate and feed contiguous declared raw chunks, no joined source."""
    _digest(expected);_int(n,0,MAX_TOTAL_BYTES);_int(offset,0,MAX_TOTAL_BYTES)
    if n>MAX_TOTAL_BYTES-offset:raise ValueError("Transfer size cap.")
    if type(chunks) is not list or len(chunks)>MAX_CHUNKS:raise ValueError("Chunk count cap.")
    part_hash=hashlib.sha256();end=offset+n
    for chunk in chunks:
        _keys(chunk,{"offset","length","sha256","base64"})
        start=_int(chunk["offset"],0,MAX_TOTAL_BYTES);length=_int(chunk["length"],1,MAX_CHUNK_BYTES)
        if start!=offset or length>end-offset:raise ValueError("Missing, duplicate or reordered chunk.")
        digest=_digest(chunk["sha256"]);encoded=chunk["base64"]
        if type(encoded) is not str or len(encoded)!=4*((length+2)//3):
            raise ValueError("Invalid chunk encoding.")
        try:data=base64.b64decode(encoded,validate=True)
        except (ValueError,binascii.Error):raise ValueError("Invalid base64.") from None
        if len(data)!=length or base64.b64encode(data).decode("ascii")!=encoded:
            raise ValueError("Noncanonical or wrong length chunk.")
        if _sha(data)!=digest:raise ValueError("Chunk digest mismatch.")
        part_hash.update(data);scanner.consume(data);offset+=length
    if offset!=end or part_hash.hexdigest()!=expected:
        raise ValueError("Transfer byte or digest mismatch.")
    return offset

def _reconstruct(prefix):
    s=_dependency(check_disk=True)
    _keys(prefix,{"total_bytes","source_sha256","chunks"})
    cursor=_int(prefix["total_bytes"],0,MAX_TOTAL_BYTES)
    expected=_digest(prefix["source_sha256"])
    scanner=s._Scanner()
    _consume(scanner,prefix["chunks"],0,cursor,expected)
    if scanner.source.hexdigest()!=expected or scanner.offset+scanner.line_length!=cursor:
        raise ValueError("Prefix conservation failure.")
    if len(encode(prefix))>MAX_ENVELOPE_BYTES:raise ValueError("Prefix envelope cap.")
    # Crucially, do NOT call finish() at the prefix cursor. Any nonempty
    # pending physical line may be completed by suffix bytes, so its exact
    # hash and bounded prefix buffer are restored by replay rather than
    # serializing internal hash state or classifying an incomplete line.
    cp=dict(schema="l16-stream-checkpoint-v1",pinned_root_sha256=ROOT_SHA,pinned_stream_sha256=STREAM_SHA,
        prefix_sha256=expected,cursor=cursor,completed_bytes=scanner.offset,completed_lines=len(scanner.lines),
        accepted=scanner.accepted,rejected=len(scanner.lines)-scanner.accepted,
        completed_receipts_sha256=_sha(encode(scanner.lines)),pending_bytes=scanner.line_length,
        pending_sha256=scanner.line_hash.hexdigest(),pending_buffered_bytes=len(scanner.line_prefix),
        pending_over_line_limit=scanner.line_length>s.MAX_LINE_BYTES)
    return scanner,cp

def checkpoint(prefix):
    """Hash-only state receipt from actual supplied prefix, no final-line flush."""
    return _reconstruct(prefix)[1]

def resume(request):
    """Reconstruct exact prefix and then continue the same physical-line scanner."""
    _keys(request,{"prefix","checkpoint","total_bytes","source_sha256","suffix_bytes","suffix_sha256","suffix_chunks"})
    total=_int(request["total_bytes"],0,MAX_TOTAL_BYTES);expected=_digest(request["source_sha256"])
    n=_int(request["suffix_bytes"],0,MAX_TOTAL_BYTES);suffix_sha=_digest(request["suffix_sha256"])
    scanner,cp=_reconstruct(request["prefix"])
    declared=request["checkpoint"];_keys(declared,set(cp))
    # Exact primitive types avoid Python bool/int equality aliasing.
    if any(type(declared[k]) is not type(v) or declared[k]!=v for k,v in cp.items()):
        raise ValueError("Stale or forged checkpoint.")
    cursor=cp["cursor"]
    if cursor+n!=total:raise ValueError("Total length mismatch.")
    parts=request["suffix_chunks"]
    if type(parts) is not list or len(parts)+len(request["prefix"]["chunks"])>MAX_CHUNKS:
        raise ValueError("Combined chunk cap.")
    _consume(scanner,parts,cursor,n,suffix_sha)
    if scanner.source.hexdigest()!=expected:
        raise ValueError("Complete source digest mismatch.")
    if len(encode(request))>MAX_ENVELOPE_BYTES:raise ValueError("Resume envelope cap.")
    # Only final complete-source end can flush unterminated physical line.
    scanner.finish()
    if scanner.offset!=total:raise ValueError("Line conservation failure.")
    audit=dict(source_sha256=expected,total_bytes=total,
               counts=dict(lines=len(scanner.lines),accepted=scanner.accepted,rejected=len(scanner.lines)-scanner.accepted),
               line_receipts=scanner.lines)
    result=dict(schema="l16-stream-resume-v1",checkpoint_sha256=_sha(encode(cp)),cursor=cursor,audit=audit)
    if len(encode(result))+1>MAX_RESULT_BYTES:raise ValueError("Result cap.")
    return result

def main():
    try:
        if len(sys.argv)!=1:raise ValueError("Unexpected args.")
        s=_dependency(check_disk=True);raw=sys.stdin.buffer.read(MAX_ENVELOPE_BYTES+1)
        if len(raw)>MAX_ENVELOPE_BYTES:raise ValueError("Envelope cap.")
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=s._pairs,parse_int=s._integer,
                       parse_float=s._bad_number,parse_constant=s._bad_number)
        if type(req) is not dict:raise ValueError("Invalid envelope.")
        if req.get("operation")=="checkpoint":
            _keys(req,{"operation","prefix"});result=checkpoint(req["prefix"])
        elif req.get("operation")=="resume":
            _keys(req,{"operation","prefix","checkpoint","total_bytes","source_sha256","suffix_bytes","suffix_sha256","suffix_chunks"})
            result=resume({k:v for k,v in req.items() if k!="operation"})
        else:raise ValueError("Invalid operation.")
        sys.stdout.buffer.write(encode(result)+b"\n");return 0
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError):
        sys.stderr.write('{"error":{"code":"INVALID_INPUT"}}\n');return 2
if __name__=="__main__":raise SystemExit(main())
