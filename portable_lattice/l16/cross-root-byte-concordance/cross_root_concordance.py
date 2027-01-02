"""Detached exact relative byte-range comparison, only disclosed proof-backed bytes."""
import base64,hashlib,json,sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l16/byte-range-cover/byte_range_cover.py",11509,"5f0790d37daf89369a9bd1aefe2c0532711ba4a4cdac26d6983e9115e3c3d8b7"),
("portable_lattice/l16/physical-line-proof/physical_proof.py",11216,"1817d508bbb95de10e315d2b0095fd7b85f63ff15a657f85fe31098e5d1c8f84"),
("portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py",11117,"1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7"),
("portable_lattice/l16/stream-resume/stream_resume.py",9453,"88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0"),
("portable_lattice/l16/chunk-stream/stream_quarantine.py",6403,"9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d"),
("portable_lattice/l16/quarantine.py",4694,"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"))
MAX_INPUT=16*1024*1024
MAX_OUTPUT=1024*1024
MAX_SOURCE=2*1024*1024
STATUSES=("both_known","left_only","right_only","both_unknown")
def require(x):
    if not x:raise ValueError("INVALID_CROSS_ROOT_CONCORDANCE")
def rawsha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(v):return rawsha(canon(v))
def pins():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel;require(not p.is_symlink())
        with p.open("rb") as f:b=f.read(n+1)
        require(len(b)==n and rawsha(b)==h);out.append((p,b))
    return out
try:
    p,b=pins()[0];E=ModuleType("_l16_exact_E");E.__file__=str(p)
    exec(compile(b,str(p),"exec",dont_inherit=True),E.__dict__)
except (ValueError,ImportError,OSError,SyntaxError):
    if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
    raise
def exact(x,ks):require(type(x) is dict and set(x)==set(ks))
def selected(p):
    proof=p["proof"];meta=proof["selected_lines"];wire=p["selected_raw_lines"]
    require(len(meta)==len(wire)<=64)
    total=proof["total_bytes"];out=[];prev=0;total_selected=0;ord0=0
    for m,w in zip(meta,wire):
        i=m["line"];a=m["offset"];b=a+m["length"]
        require(i>ord0 and w["line"]==i and 0<=prev<=a<b<=total)
        if i==ord0+1:require(a==prev)
        raw=base64.b64decode(w["base64"],validate=True)
        require(base64.b64encode(raw).decode("ascii")==w["base64"] and len(raw)==b-a and rawsha(raw)==m["sha256"])
        require(b"\n" not in raw[:-1] and raw.endswith(b"\n")==m["terminated_by_lf"])
        out.append((a,b,m,memoryview(raw)));prev=b;ord0=i;total_selected+=b-a
    require(total_selected<=MAX_SOURCE);return out,total_selected
def range_data(q,selected_lines,actual):
    a,b=q["start_offset"],q["end_offset_exclusive"];pos=a
    fragments=[];runs=[];gaps=[];parts=[];active=None;h=None;known=0
    def flush():
        nonlocal active,h
        if active is not None:
            runs.append(dict(start_offset=active[0],end_offset_exclusive=active[1],length=active[1]-active[0],sha256=h.hexdigest()));active=None;h=None
    for x,y,m,raw in selected_lines:
        lo,hi=max(a,x),min(b,y)
        if lo>=hi:continue
        require(pos<=lo)
        if pos<lo:flush();gaps.append(dict(start_offset=pos,end_offset_exclusive=lo,length=lo-pos))
        piece=raw[lo-x:hi-x];require(len(piece)==hi-lo)
        f=dict(line=m["line"],start_offset=lo,end_offset_exclusive=hi,length=hi-lo,line_local_start=lo-x,
               slice_sha256=rawsha(piece),line_sha256=m["sha256"],status=m["status"],line_terminated_by_lf=m["terminated_by_lf"])
        if m["status"]=="rejected":f["reason"]=m["reason"]
        fragments.append(f);parts.append((lo-a,hi-a,piece))
        if active is None:active=[lo,hi];h=hashlib.sha256()
        else:require(active[1]==lo);active[1]=hi
        h.update(piece);known+=hi-lo;pos=hi
    flush()
    if pos<b:gaps.append(dict(start_offset=pos,end_offset_exclusive=b,length=b-pos))
    unknown=b-a-known
    require(sum(z["length"] for z in runs)==known and sum(z["length"] for z in gaps)==unknown)
    complete=known==b-a
    rh=rawsha(b"") if a==b else runs[0]["sha256"] if complete else None
    status="empty_scope" if a==b else "complete" if complete else "partial" if known else "none"
    require(actual==dict(q,status=status,requested_byte_count=b-a,covered_byte_count=known,unverified_byte_count=unknown,requested_range_sha256=rh,verified_fragments=fragments,covered_runs=runs,unverified_gaps=gaps))
    return dict(query=q,parts=parts,covered=known,complete=complete,range_sha=rh)
def qualify(side):
    exact(side,("cover_request","cover_receipt_sha256"));q=side["cover_request"]
    require(q["physical_request"]["operation"]=="verify")
    actual=E.audit(q);require(digest(actual)==side["cover_receipt_sha256"])
    p=q["physical_request"];require(actual["root_sha256"]==p["expected_root"] and actual["whole_source_verified"] is False and actual["missing_bytes_recovered"] is False)
    ls,size=selected(p);require(size==actual["selected_byte_count"])
    ranges=q["ranges"];require(len(ranges)==len(actual["ranges"]))
    out={}
    for z,r in zip(ranges,actual["ranges"]):
        require(z["range_id"] not in out);out[z["range_id"]]=range_data(z,ls,r)
    require(sum(r["covered"] for r in out.values())==actual["aggregate_covered_byte_count"])
    require(sum(r["query"]["end_offset_exclusive"]-r["query"]["start_offset"] for r in out.values())==actual["aggregate_requested_byte_count"])
    total=p["proof"]["total_bytes"];full=any(r["complete"] and r["query"]["start_offset"]==0 and r["query"]["end_offset_exclusive"]==total for r in out.values())
    require(actual["full_range_digest_matches_committed_source_hash"]==(True if full else None))
    for r in out.values():
        if r["complete"] and r["query"]["start_offset"]==0 and r["query"]["end_offset_exclusive"]==total:require(r["range_sha"]==p["proof"]["source_sha256"])
    return actual,out
def compare(l,r,i):
    a=l["query"];b=r["query"];n=a["end_offset_exclusive"]-a["start_offset"]
    require(n==b["end_offset_exclusive"]-b["start_offset"])
    lp,rp=l["parts"],r["parts"]
    cuts=sorted({0,n}|{e for p in lp+rp for e in p[:2]})
    count=dict.fromkeys(STATUSES,0);eq=ne=0;first_eq=first_ne=None
    li=ri=0
    for x,y in zip(cuts,cuts[1:]):
        while li<len(lp) and lp[li][1]<=x:li+=1
        while ri<len(rp) and rp[ri][1]<=x:ri+=1
        u=lp[li] if li<len(lp) and lp[li][0]<=x<lp[li][1] else None
        v=rp[ri] if ri<len(rp) and rp[ri][0]<=x<rp[ri][1] else None
        if u is not None and v is not None:
            require(y<=u[1] and y<=v[1]);count["both_known"]+=y-x
            p=u[2][x-u[0]:y-u[0]];q=v[2][x-v[0]:y-v[0]]
            # Only jointly disclosed slice bytes iterated; hidden gaps never expanded.
            require(len(p)==len(q)==y-x)
            for j,(s,t) in enumerate(zip(p,q)):
                if s==t:
                    eq+=1
                    if first_eq is None:first_eq=x+j
                else:
                    ne+=1
                    if first_ne is None:first_ne=x+j
        elif u is not None:count["left_only"]+=y-x
        elif v is not None:count["right_only"]+=y-x
        else:count["both_unknown"]+=y-x
    require(sum(count.values())==n and count["both_known"]==eq+ne)
    require(count["both_known"]+count["left_only"]==l["covered"] and count["both_known"]+count["right_only"]==r["covered"])
    complete=l["complete"] and r["complete"]
    require(complete==(count["both_known"]==n))
    conclusion="empty_scope" if n==0 else ("equal" if not ne else "different") if complete else "withheld_incomplete"
    return dict(pair_ordinal=i,left_start_offset=a["start_offset"],right_start_offset=b["start_offset"],byte_length=n,coverage=count,
                equal_observed_bytes=eq,different_observed_bytes=ne,first_equal_relative_offset=first_eq,first_difference_relative_offset=first_ne,
                observed_difference=bool(ne),whole_pair_comparison=conclusion)
def audit(req):
    pins();exact(req,("left","right","range_pairs"));require(len(canon(req))<=MAX_INPUT)
    le,l=qualify(req["left"]);re,r=qualify(req["right"])
    require(le["root_sha256"]!=re["root_sha256"])
    pairs=req["range_pairs"];require(type(pairs) is list and 1<=len(pairs)==len(l)==len(r)<=8)
    got_l=set();got_r=set();out=[]
    for i,z in enumerate(pairs):
        exact(z,("left_range_id","right_range_id"));a=z["left_range_id"];b=z["right_range_id"]
        require(type(a) is str and type(b) is str and a in l and b in r and a not in got_l and b not in got_r)
        got_l.add(a);got_r.add(b);out.append(compare(l[a],r[b],i))
    n=sum(z["byte_length"] for z in out);require(n<=MAX_SOURCE)
    coverage={k:sum(z["coverage"][k] for z in out) for k in STATUSES}
    eq=sum(z["equal_observed_bytes"] for z in out);ne=sum(z["different_observed_bytes"] for z in out)
    require(sum(coverage.values())==n and eq+ne==coverage["both_known"])
    result=dict(schema="pocket.lattice.l16.cross_root_byte_concordance.v1",
                scope="Explicit equal-length relative byte offsets on two distinct caller-pinned roots; actual disclosed overlaps only, no source identity or hidden bytes inferred.",
                input_sha256=digest(req),left_cover_receipt_sha256=req["left"]["cover_receipt_sha256"],right_cover_receipt_sha256=req["right"]["cover_receipt_sha256"],
                pair_count=len(out),aggregate_byte_length=n,aggregate_coverage=coverage,aggregate_equal_observed_bytes=eq,aggregate_different_observed_bytes=ne,pairs=out,
                source_authenticity_verified=False,source_identity_inferred=False,missing_bytes_recovered=False,raw_payload_disclosed=False)
    require(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        s=E.D.c.B._dependency(check_disk=True)
        q=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=s._pairs,parse_int=s._integer,parse_float=s._bad_number,parse_constant=s._bad_number)
        sys.stdout.buffer.write(canon(audit(q))+b"\n");return 0
    except (ValueError,TypeError,KeyError,OSError,RecursionError,OverflowError):
        print('{"error":"INVALID_CROSS_ROOT_CONCORDANCE"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
