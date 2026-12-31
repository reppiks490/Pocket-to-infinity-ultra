"""Fixed common-source multi-seam replay consensus over supplied synthetic bytes."""
from __future__ import annotations
import base64
import binascii
import hashlib
import json
from pathlib import Path
import sys
from types import ModuleType

ROOT=Path(__file__).resolve().parents[3]
PINS=(
    ("portable_lattice/l16/stream-resume/stream_resume.py",9453,"88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0"),
    ("portable_lattice/l16/chunk-stream/stream_quarantine.py",6403,"9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d"),
    ("portable_lattice/l16/quarantine.py",4694,"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"),
)
MAX_SOURCE_BYTES=2*1024*1024
MAX_LINES=10000
MAX_SEAMS=4
MAX_WIRE=16*1024*1024
MAX_OUTPUT=8*1024*1024
MAX_CHUNK_BYTES=1024*1024
MAX_CHUNKS=1024
MAX_LINE_BYTES=64*1024
def require(ok):
    if not ok:raise ValueError("invalid_checkpoint_consensus")
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def rawsha(b):return hashlib.sha256(b).hexdigest()
def encode(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False,separators=(",",":")).encode("ascii")
def digest(v):return rawsha(encode(v))
def _hash(v):require(type(v) is str and len(v)==64 and all(c in "0123456789abcdef" for c in v));return v
def _int(v,lo,hi):require(type(v) is int and lo<=v<=hi);return v
def _read_pins():
    saved=[]
    try:
        for rel,size,pin in PINS:
            p=ROOT/rel
            if p.is_symlink():raise ValueError("pinned_dependency_mismatch")
            with p.open("rb") as f:b=f.read(size+1)
            require(len(b)==size and rawsha(b)==pin)
            saved.append((p,b))
    except OSError:raise ValueError("pinned_dependency_mismatch") from None
    return saved
def _load():
    # All three literal reviewed dependencies verified against exact
    # source pins before either entrypoint executes. B's own checked loader
    # independently activates exact stream and root bytes through its fixed
    # local import gate. A direct verified root is used for monolithic parity.
    saved=_read_pins();mods=[]
    for index,name in ((0,"_lattice_l16_consensus_exact_B"),(2,"_lattice_l16_consensus_exact_monolithic")):
        p,b=saved[index];m=ModuleType(name);m.__file__=str(p)
        exec(compile(b,str(p),"exec",dont_inherit=True),m.__dict__);mods.append(m)
    return tuple(mods)
try:B,MONOLITHIC=_load()
except (ValueError,OSError,ImportError,SyntaxError):
    if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
    raise
def _decode(s,maximum):
    require(type(s) is str and len(s)<=4*((maximum+2)//3))
    try:b=base64.b64decode(s,validate=True)
    except (ValueError,binascii.Error):raise ValueError("invalid_base64") from None
    require(len(b)<=maximum and base64.b64encode(b).decode("ascii")==s)
    return b
def _bind_chunks(chunks,raw,start,end):
    """Independent exact byte equality with authority slice, not hash only."""
    require(type(chunks) is list and len(chunks)<=MAX_CHUNKS)
    position=start
    for c in chunks:
        exact(c,("offset","length","sha256","base64"))
        i=_int(c["offset"],0,len(raw));n=_int(c["length"],1,MAX_CHUNK_BYTES)
        require(i==position and n<=end-position)
        data=_decode(c["base64"],n)
        require(len(data)==n and data==raw[position:position+n] and rawsha(data)==_hash(c["sha256"]))
        position+=n
    require(position==end)

def _monolithic_inventory(raw):
    # Guard before split: even malformed 2MiB source with millions of LF
    # must fail closed without excessive independent line expansion.
    physical_count=raw.count(b"\n")+int(bool(raw) and not raw.endswith(b"\n"))
    require(physical_count<=MAX_LINES)
    report=MONOLITHIC.quarantine(raw)
    require(report["input_sha256"]==rawsha(raw))
    classes={}
    for status,list_name in (("accepted","accepted"),("rejected","rejected")):
        for x in report[list_name]:
            ordinal=x["line"]
            require(type(ordinal) is int and ordinal not in classes)
            classes[ordinal]=dict(sha256=x["sha256"],status=status)
            if status=="rejected":classes[ordinal]["reason"]=x["reason"]
    require(set(classes)==set(range(1,physical_count+1)))
    counts=dict(lines=physical_count,accepted=len(report["accepted"]),rejected=len(report["rejected"]))
    require(report["counts"]==counts and counts["lines"]==counts["accepted"]+counts["rejected"])
    # Independent physical segmentation: split LF, reattach delimiter to
    # all preceding segments; final nonempty tail only if no terminal LF.
    pieces=raw.split(b"\n");lines=[p+b"\n" for p in pieces[:-1]]
    if pieces[-1]:lines.append(pieces[-1])
    stream=[];inventory=[];offset=0
    for ordinal,line in enumerate(lines,1):
        actual=classes[ordinal];h=rawsha(line)
        require(h==actual["sha256"])
        row=dict(line=ordinal,offset=offset,length=len(line),**actual)
        stream.append(row);inventory.append(dict(row,terminated_by_lf=line.endswith(b"\n")))
        offset+=len(line)
    require(offset==len(raw) and len(stream)==physical_count)
    return counts,stream,inventory

def _same_primitives(a,b):
    require(type(a) is dict and set(a)==set(b))
    return all(type(a[k]) is type(v) and a[k]==v for k,v in b.items())

def audit(req):
    _read_pins()
    exact(req,("source_base64","source_sha256","seams"))
    require(len(encode(req))<=MAX_WIRE)
    raw=_decode(req["source_base64"],MAX_SOURCE_BYTES);total=len(raw);source_sha=rawsha(raw)
    require(source_sha==_hash(req["source_sha256"]))
    seams=req["seams"];require(type(seams) is list and 1<=len(seams)<=MAX_SEAMS)
    counts,stream,inventory=_monolithic_inventory(raw)
    common_audit=dict(source_sha256=source_sha,total_bytes=total,counts=counts,line_receipts=stream)
    seen=set();details=[]
    for s in seams:
        exact(s,("resume","resume_receipt_sha256"))
        expected_resume_digest=_hash(s["resume_receipt_sha256"])
        r=s["resume"]
        exact(r,("prefix","checkpoint","total_bytes","source_sha256","suffix_bytes","suffix_sha256","suffix_chunks"))
        prefix=r["prefix"];exact(prefix,("total_bytes","source_sha256","chunks"))
        cursor=_int(prefix["total_bytes"],0,total)
        require(cursor not in seen);seen.add(cursor)
        require(_int(r["total_bytes"],0,MAX_SOURCE_BYTES)==total and _hash(r["source_sha256"])==source_sha)
        require(_int(r["suffix_bytes"],0,total)==total-cursor)
        prefix_sha=rawsha(raw[:cursor]);suffix_sha=rawsha(raw[cursor:])
        require(_hash(prefix["source_sha256"])==prefix_sha and _hash(r["suffix_sha256"])==suffix_sha)
        require(type(prefix["chunks"]) is list and type(r["suffix_chunks"]) is list and len(prefix["chunks"])+len(r["suffix_chunks"])<=MAX_CHUNKS)
        _bind_chunks(prefix["chunks"],raw,0,cursor);_bind_chunks(r["suffix_chunks"],raw,cursor,total)
        # Independently derive committed LF records and unfinished line
        # bytes. Prefix EOF cannot finalize an unterminated pending line.
        completed=raw[:cursor].count(b"\n");end=raw.rfind(b"\n",0,cursor)+1
        pending=raw[end:cursor];committed=stream[:completed]
        require(sum(x["length"] for x in committed)==end)
        committed_accepted=sum(x["status"]=="accepted" for x in committed)
        cp=dict(schema="l16-stream-checkpoint-v1",pinned_root_sha256=PINS[2][2],pinned_stream_sha256=PINS[1][2],
                prefix_sha256=prefix_sha,cursor=cursor,completed_bytes=end,completed_lines=completed,
                accepted=committed_accepted,rejected=completed-committed_accepted,completed_receipts_sha256=digest(committed),
                pending_bytes=len(pending),pending_sha256=rawsha(pending),pending_buffered_bytes=len(pending) if len(pending)<=MAX_LINE_BYTES else 0,
                pending_over_line_limit=len(pending)>MAX_LINE_BYTES)
        actual_cp=B.checkpoint(prefix)
        require(_same_primitives(actual_cp,cp) and _same_primitives(r["checkpoint"],cp))
        # Actual B replays prefix and suffix again using same reviewed A
        # scanner. Full exact receipt must agree with actual monolithic
        # root + independent physical offsets/hash oracle and caller pin.
        actual=B.resume(r)
        expected=dict(schema="l16-stream-resume-v1",checkpoint_sha256=digest(cp),cursor=cursor,audit=common_audit)
        require(encode(actual)==encode(expected) and digest(actual)==expected_resume_digest)
        final=inventory[completed] if pending else None
        if final is not None:require(final["offset"]==end and final["length"]>=len(pending))
        details.append(dict(cursor=cursor,prefix_sha256=prefix_sha,suffix_sha256=suffix_sha,
            checkpoint_sha256=digest(cp),resume_receipt_sha256=digest(actual),completed_lines=completed,completed_bytes=end,
            completed_accepted_lines=committed_accepted,completed_rejected_lines=completed-committed_accepted,
            completed_receipts_sha256=cp["completed_receipts_sha256"],pending_bytes=len(pending),pending_sha256=cp["pending_sha256"],
            pending_buffered_bytes=cp["pending_buffered_bytes"],pending_over_line_limit=cp["pending_over_line_limit"],
            pending_line_ordinal=completed+1 if pending else None,pending_line_final_status=final["status"] if final else None,
            pending_line_final_reason=final.get("reason") if final else None,
            split_crlf=0<cursor<total and raw[cursor-1:cursor+1]==b"\r\n",
            next_byte_is_utf8_continuation=cursor<total and 128<=raw[cursor]<=191,
            remaining_source_bytes=total-cursor,remaining_final_line_count=len(inventory)-completed,
            pending_at_source_end=bool(pending) and cursor==total))
    details.sort(key=lambda s:s["cursor"])
    result=dict(schema="pocket.lattice.l16.checkpoint_consensus.v1",
        scope="Exact same supplied byte source only; no persistence, authenticity, missing-byte recovery or independent external completeness.",
        input_sha256=digest(req),source_sha256=source_sha,total_bytes=total,counts=counts,
        common_stream_audit_sha256=digest(common_audit),line_inventory_sha256=digest(inventory),line_inventory=inventory,
        seam_count=len(details),seam_consensus=details,all_actual_resumes_agree=True,
        raw_payload_disclosed=False,source_authenticity_verified=False,missing_bytes_recovered=False)
    require(len(encode(result))+1<=MAX_OUTPUT)
    return result

def main():
    try:
        require(not sys.argv[1:])
        stream=B._dependency(check_disk=True)
        raw=sys.stdin.buffer.read(MAX_WIRE+1);require(len(raw)<=MAX_WIRE)
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=stream._pairs,parse_int=stream._integer,
                       parse_float=stream._bad_number,parse_constant=stream._bad_number)
        sys.stdout.buffer.write(encode(audit(req))+b"\n");return 0
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError,OSError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
