"""Detached exact byte-range coverage from actual selected physical proofs."""
from __future__ import annotations
import base64
import binascii
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType
import unicodedata

ROOT=Path(__file__).resolve().parents[3]
PINS=(
    ("portable_lattice/l16/physical-line-proof/physical_proof.py",11216,"1817d508bbb95de10e315d2b0095fd7b85f63ff15a657f85fe31098e5d1c8f84"),
    ("portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py",11117,"1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7"),
    ("portable_lattice/l16/stream-resume/stream_resume.py",9453,"88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0"),
    ("portable_lattice/l16/chunk-stream/stream_quarantine.py",6403,"9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d"),
    ("portable_lattice/l16/quarantine.py",4694,"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"),
)
MAX_INPUT=8*1024*1024
MAX_OUTPUT=1024*1024
MAX_SOURCE=2*1024*1024
MAX_SELECTED=64
MAX_RANGES=8
MAX_FRAGMENTS=MAX_SELECTED*MAX_RANGES
MAX_GAPS=(MAX_SELECTED+1)*MAX_RANGES
def require(ok):
    if not ok:raise ValueError("INVALID_BYTE_RANGE_COVER")
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def rawsha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(v):return rawsha(canon(v))
def _digest(s):require(type(s) is str and len(s)==64 and all(c in "0123456789abcdef" for c in s));return s
def _pins():
    saved=[]
    try:
        for rel,size,pin in PINS:
            p=ROOT/rel
            if p.is_symlink():raise ValueError("DEPENDENCY_MISMATCH")
            with p.open("rb") as f:b=f.read(size+1)
            require(len(b)==size and rawsha(b)==pin)
            saved.append((p,b))
    except OSError:raise ValueError("DEPENDENCY_MISMATCH") from None
    return saved
def _load():
    # Literal complete reviewed closure preflight before executing held D
    # bytes. D's existing C/B/stream/root loader checks the same fixed sources.
    p,b=_pins()[0];m=ModuleType("_lattice_l16_detached_byte_cover_exact_D");m.__file__=str(p)
    exec(compile(b,str(p),"exec",dont_inherit=True),m.__dict__)
    return m
try:D=_load()
except (ValueError,OSError,ImportError,SyntaxError):
    if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
    raise

def _decode(s,maximum):
    require(type(s) is str and len(s)<=4*((maximum+2)//3))
    try:b=base64.b64decode(s,validate=True)
    except (ValueError,binascii.Error):raise ValueError("INVALID_BYTE_RANGE_COVER") from None
    require(len(b)<=maximum and base64.b64encode(b).decode("ascii")==s)
    return b
def _selected(request,verified):
    # Independently recheck selected physical bytes and exact offsets/hashes/
    # classes against actual D's verified metadata. No unselected line bytes,
    # no D.prove or full-source reconstruction from a selective proof.
    p=request["proof"];lines=p["selected_lines"];wire=request["selected_raw_lines"]
    require(len(lines)==len(wire)==verified["selected_count"]<=MAX_SELECTED)
    total=p["total_bytes"];require(type(total) is int and 0<=total<=MAX_SOURCE)
    out=[];prev_end=0;prev_ord=0;byte_count=accepted=rejected=0
    for m,w in zip(lines,wire):
        line=m["line"];start=m["offset"];length=m["length"];end=start+length
        require(type(line) is int and line>prev_ord and w["line"]==line and type(w["line"]) is int)
        require(type(start) is int and type(length) is int and 0<=prev_end<=start<end<=total)
        if line==prev_ord+1:require(start==prev_end)
        if line==p["counts"]["lines"]:require(end==total)
        raw=_decode(w["base64"],length)
        require(len(raw)==length and raw and rawsha(raw)==m["sha256"])
        require(b"\n" not in raw[:-1] and raw.endswith(b"\n")==m["terminated_by_lf"])
        # Classify the *whole disclosed line*, never arbitrary sliced bytes.
        q=D.c.MONOLITHIC.quarantine(raw)
        require(q["input_sha256"]==m["sha256"] and q["counts"]["lines"]==1)
        if m["status"]=="accepted":
            require(q["counts"]["accepted"]==1 and q["accepted"][0]["sha256"]==m["sha256"]);accepted+=1
        else:
            require(q["counts"]["rejected"]==1 and q["rejected"][0]["sha256"]==m["sha256"] and q["rejected"][0]["reason"]==m["reason"]);rejected+=1
        byte_count+=length;require(byte_count<=MAX_SOURCE)
        out.append((m,raw));prev_end=end;prev_ord=line
    require(byte_count==verified["selected_byte_count"] and accepted==verified["selected_accepted"] and rejected==verified["selected_rejected"])
    return out,total,byte_count

def _ranges(raw,total):
    require(type(raw) is list and 1<=len(raw)<=MAX_RANGES)
    out=[];names=set()
    for r in raw:
        exact(r,("range_id","start_offset","end_offset_exclusive"))
        name=r["range_id"]
        require(type(name) is str and bool(name.strip()) and len(name.encode("utf-8","strict"))<=128 and name not in names)
        require(not any(unicodedata.category(c) in ("Cc","Cf","Cs","Zl","Zp") for c in name));names.add(name)
        a,b=r["start_offset"],r["end_offset_exclusive"]
        require(type(a) is int and type(b) is int and ((0<=a<b<=total) if total else (a==b==0 and len(raw)==1)))
        out.append(dict(r))
    ordered=sorted((r["start_offset"],r["end_offset_exclusive"]) for r in out)
    require(all(a[1]<=b[0] for a,b in zip(ordered,ordered[1:])))
    require(sum(b-a for a,b in ordered)<=total)
    return out

def _cover(q,selected):
    a,b=q["start_offset"],q["end_offset_exclusive"];position=a
    fragments=[];runs=[];gaps=[];active=None;active_hash=None
    covered=0
    def flush():
        nonlocal active,active_hash
        if active is not None:
            active["sha256"]=active_hash.hexdigest()
            runs.append(active);active=None;active_hash=None
    for m,raw in selected:
        start=m["offset"];end=start+m["length"]
        lo=max(a,start);hi=min(b,end)
        if lo>=hi:continue
        require(position<=lo)
        if position<lo:
            flush();gaps.append(dict(start_offset=position,end_offset_exclusive=lo,length=lo-position))
        local=lo-start;part=memoryview(raw)[local:hi-start]
        require(len(part)==hi-lo)
        f=dict(line=m["line"],start_offset=lo,end_offset_exclusive=hi,length=hi-lo,line_local_start=local,
               slice_sha256=rawsha(part),line_sha256=m["sha256"],status=m["status"],line_terminated_by_lf=m["terminated_by_lf"])
        if m["status"]=="rejected":f["reason"]=m["reason"]
        fragments.append(f)
        if active is None:
            active=dict(start_offset=lo,end_offset_exclusive=hi,length=hi-lo);active_hash=hashlib.sha256()
        else:
            require(active["end_offset_exclusive"]==lo)
            active["end_offset_exclusive"]=hi;active["length"]+=hi-lo
        active_hash.update(part);covered+=hi-lo;position=hi
    flush()
    if position<b:gaps.append(dict(start_offset=position,end_offset_exclusive=b,length=b-position))
    gap_bytes=sum(g["length"] for g in gaps)
    require(sum(x["length"] for x in fragments)==covered==sum(x["length"] for x in runs))
    require(covered+gap_bytes==b-a)
    partition=sorted([(x["start_offset"],x["end_offset_exclusive"]) for x in runs+gaps])
    cursor=a
    for lo,hi in partition:require(lo==cursor and hi>lo);cursor=hi
    require(cursor==b)
    if a==b:status="empty_scope";range_sha=rawsha(b"")
    elif not gap_bytes:
        require(len(runs)==1 and runs[0]["start_offset"]==a and runs[0]["end_offset_exclusive"]==b)
        status="complete";range_sha=runs[0]["sha256"]
    else:status="partial" if covered else "none";range_sha=None
    return dict(q,status=status,requested_byte_count=b-a,covered_byte_count=covered,unverified_byte_count=gap_bytes,
                requested_range_sha256=range_sha,verified_fragments=fragments,covered_runs=runs,unverified_gaps=gaps)

def audit(req):
    _pins()
    exact(req,("physical_request","verification_receipt_sha256","ranges"))
    require(len(canon(req))<=MAX_INPUT)
    p=req["physical_request"];require(type(p) is dict and p.get("operation")=="verify")
    expected=_digest(req["verification_receipt_sha256"])
    # Actual D selected-only verification; no invocation of prove, no source
    # data outside selected raw physical lines, and no new proof algebra.
    verified=D.verify(p)
    require(verified["schema"]=="l16-physical-line-verification-v1" and verified["verified"] is True)
    require(digest(verified)==expected and verified["root_sha256"]==p["expected_root"] and verified["proof_sha256"]==digest(p["proof"]))
    require(verified["whole_source_verified"] is False and verified["source_authenticity_verified"] is False)
    selected,total,selected_bytes=_selected(p,verified)
    ranges=_ranges(req["ranges"],total);out=[_cover(r,selected) for r in ranges]
    fragments=sum(len(r["verified_fragments"]) for r in out);gaps=sum(len(r["unverified_gaps"]) for r in out)
    requested=sum(r["requested_byte_count"] for r in out);covered=sum(r["covered_byte_count"] for r in out);unknown=sum(r["unverified_byte_count"] for r in out)
    require(fragments<=MAX_FRAGMENTS and gaps<=MAX_GAPS and requested<=total and covered<=selected_bytes and covered+unknown==requested)
    # A supplied explicit complete full-source range allows an additional
    # independent SHA consistency check against committed header. A partial
    # range, even if its hash exists, cannot claim whole source consistency.
    full_check=None
    for r in out:
        if r["start_offset"]==0 and r["end_offset_exclusive"]==total and r["requested_range_sha256"] is not None:
            require(r["requested_range_sha256"]==p["proof"]["source_sha256"])
            full_check=True
    result=dict(schema="pocket.lattice.l16.byte_range_cover.v1",
        scope="Caller-pinned selected physical proof byte ranges only; exact provided-byte slices, gaps withheld, no hidden-byte recovery or external authenticity.",
        input_sha256=digest(req),verification_receipt_sha256=expected,root_sha256=verified["root_sha256"],proof_sha256=verified["proof_sha256"],
        committed_source_sha256=p["proof"]["source_sha256"],committed_source_total_bytes=total,selected_line_count=verified["selected_count"],
        selected_byte_count=selected_bytes,aggregate_requested_byte_count=requested,aggregate_covered_byte_count=covered,aggregate_unverified_byte_count=unknown,
        full_range_digest_matches_committed_source_hash=full_check,ranges=out,
        whole_source_verified=False,source_authenticity_verified=False,missing_bytes_recovered=False,raw_payload_disclosed=False)
    require(len(canon(result))+1<=MAX_OUTPUT)
    return result

def main():
    try:
        require(not sys.argv[1:])
        raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        stream=D.c.B._dependency(check_disk=True)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=stream._pairs,parse_int=stream._integer,
                       parse_float=stream._bad_number,parse_constant=stream._bad_number)
        sys.stdout.buffer.write(canon(audit(q))+b"\n");return 0
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError,OSError):
        print('{"error":"INVALID_BYTE_RANGE_COVER"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
