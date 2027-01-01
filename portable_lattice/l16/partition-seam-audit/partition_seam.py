"""Verify explicit same-root partition seam evidence without hidden reconstruction."""
import hashlib,json,re,sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l16/cross-root-byte-concordance/cross_root_concordance.py",10467,"5be1ae23823365696301a9e1067f2de6ef8f5671abee629421ce987ccfc44c92"),
("portable_lattice/l16/byte-range-cover/byte_range_cover.py",11509,"5f0790d37daf89369a9bd1aefe2c0532711ba4a4cdac26d6983e9115e3c3d8b7"),
("portable_lattice/l16/physical-line-proof/physical_proof.py",11216,"1817d508bbb95de10e315d2b0095fd7b85f63ff15a657f85fe31098e5d1c8f84"),
("portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py",11117,"1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7"),
("portable_lattice/l16/stream-resume/stream_resume.py",9453,"88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0"),
("portable_lattice/l16/chunk-stream/stream_quarantine.py",6403,"9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d"),
("portable_lattice/l16/quarantine.py",4694,"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"))
MAX_INPUT=8*1024*1024
MAX_OUTPUT=1024*1024
MAX_SOURCE=2*1024*1024
class PinError(ValueError):pass
def require(x):
    if not x:raise ValueError("INVALID_PARTITION_SEAM")
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(x):return sha(canon(x))
def pins():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        if p.is_symlink():raise PinError("DEPENDENCY_MISMATCH")
        try:
            with p.open("rb") as f:b=f.read(n+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=n or sha(b)!=h:raise PinError("DEPENDENCY_MISMATCH")
        out.append((p,b))
    return out
def load_f():
    p,b=pins()[0];f=ModuleType("_l16_seam_exact_F");f.__file__=str(p)
    exec(compile(b,str(p),"exec",dont_inherit=True),f.__dict__)
    return f
def at(a,frags,parts,k):
    for f,(lo,hi,raw) in zip(frags,parts):
        if a+lo<=k<a+hi:
            require(f["start_offset"]==a+lo and f["end_offset_exclusive"]==a+hi)
            return (f["line"],raw[k-a-lo])
    return None
def check_global(lines,header):
    h,total,counts=header
    known=[lines[k] for k in sorted(lines)]
    n=counts["lines"];prev=None
    require(len(known)<=n)
    require(sum(x[2]["status"]=="accepted" for x in known)<=counts["accepted"] and sum(x[2]["status"]=="rejected" for x in known)<=counts["rejected"])
    for a,b,m,raw in known:
        i=m["line"];require(0<=a<b<=total and len(raw)==b-a)
        if prev is not None:
            p_end,p_i=prev;require(a>=p_end and a-p_end>=i-p_i-1)
            if i==p_i+1:require(a==p_end)
        prev=b,i
def _audit(req,F):
    pins()
    exact(req,("expected_root","target","partitions"));require(len(canon(req))<=MAX_INPUT)
    root=req["expected_root"];require(type(root) is str and re.fullmatch("[0-9a-f]{64}",root) is not None)
    target=req["target"];exact(target,("start_offset","end_offset_exclusive"))
    a,b=target["start_offset"],target["end_offset_exclusive"]
    require(type(a) is int and type(b) is int and 0<=a<=b<=MAX_SOURCE)
    ps=req["partitions"];require(type(ps) is list and 1<=len(ps)<=4)
    if a==b:require(len(ps)==1 and a==0)
    cur=a;names=set();header=None;selected_total=0;lines={}; all_parts=[];reports=[];np=0;complete=True
    for i,entry in enumerate(ps,1):
        exact(entry,("range","disclosure"));r=entry["range"];exact(r,("range_id","start_offset","end_offset_exclusive"))
        lo,hi=r["start_offset"],r["end_offset_exclusive"];name=r["range_id"]
        require(type(name) is str and re.fullmatch("[A-Za-z0-9_-]{1,64}",name) is not None and name not in names)
        names.add(name)
        require(type(lo) is int and type(hi) is int and lo==cur and lo<=hi<=b and (lo<hi or a==b))
        cur=hi;d=entry["disclosure"]
        if d is None:
            require(a<b);data=[];frags=[];known=0;receipt=None;receipt_status="missing";range_status="none"
        else:
            exact(d,("cover_request","cover_receipt_sha256"));q=d["cover_request"];p=q["physical_request"]
            require(p["operation"]=="verify" and p["expected_root"]==root and canon(q["ranges"])==canon([r]))
            er,rr=F.qualify(d)
            require(er["root_sha256"]==root and len(rr)==1 and all(er[x] is False for x in ("whole_source_verified","source_authenticity_verified","missing_bytes_recovered","raw_payload_disclosed")))
            proof=p["proof"];h=(proof["source_sha256"],proof["total_bytes"],proof["counts"])
            if header is None:header=h
            require(h==header and b<=h[1])
            if a==b:require(h[1]==0)
            ls,total_bytes=F.selected(p);require(total_bytes==er["selected_byte_count"])
            selected_total+=total_bytes;require(selected_total<=MAX_INPUT)
            for x,y,m,raw in ls:
                ordinal=m["line"];old=lines.get(ordinal)
                if old is not None:require(old[0]==x and old[1]==y and old[2]==m and old[3]==raw)
                else:lines[ordinal]=(x,y,m,raw)
            rd=rr[name];require(rd["query"]==r)
            data=rd["parts"];ar=er["ranges"][0];frags=ar["verified_fragments"];known=rd["covered"];receipt=d["cover_receipt_sha256"];receipt_status="verified";range_status=ar["status"]
            require(len(data)==len(frags) and known==sum(y-x for x,y,_ in data)==ar["covered_byte_count"])
            require(rd["complete"]==(known==hi-lo))
            np+=1
        require(0<=known<=hi-lo)
        complete=complete and known==hi-lo
        all_parts.append((lo,hi,frags,data))
        reports.append(dict(partition_ordinal=i,start_offset=lo,end_offset_exclusive=hi,receipt_status=receipt_status,cover_receipt_sha256=receipt,range_status=range_status,covered_bytes=known,unverified_bytes=hi-lo-known))
    require(cur==b and np>=1 and header is not None and b<=header[1] and sum(len(x[3]) for x in all_parts)<=256)
    check_global(lines,header)
    seams=[]
    for i,(left,right) in enumerate(zip(all_parts,all_parts[1:]),1):
        k=left[1];require(k==right[0])
        l=at(left[0],left[2],left[3],k-1);r=at(right[0],right[2],right[3],k)
        if l is None or r is None:
            status="withheld_both" if l is None and r is None else "withheld_left" if l is None else "withheld_right"
        elif l[0]==r[0]:
            x,y,m,raw=lines[l[0]];require(x<k<y and l[1]==raw[k-1-x] and r[1]==raw[k-x] and l[1]!=10)
            status="interior_crlf" if l[1]==13 and r[1]==10 else "interior_line"
        else:
            x,y,m,raw=lines[l[0]];u,v,n,other=lines[r[0]]
            require(l[0]+1==r[0] and y==k==u and l[1]==10 and m["terminated_by_lf"] and l[1]==raw[-1] and r[1]==other[0])
            status="physical_line_boundary"
        seams.append(dict(seam_ordinal=i,offset=k,left_present=l is not None,right_present=r is not None,status=status))
    known=sum(x["covered_bytes"] for x in reports);unknown=sum(x["unverified_bytes"] for x in reports);require(known+unknown==b-a and complete==(unknown==0))
    full=complete and a==0 and b==header[1]
    if full:
        h=hashlib.sha256();pos=a
        # No concatenation or materialization: only actually supplied
        # per-partition clipped spans, one pass, exact contiguous coverage.
        for lo,hi,_,data in all_parts:
            for x,y,raw in data:
                require(lo+x==pos and len(raw)==y-x);h.update(raw);pos=lo+y
        require(pos==b and h.hexdigest()==header[0])
    statuses=("physical_line_boundary","interior_line","interior_crlf","withheld_left","withheld_right","withheld_both")
    counts={s:sum(x["status"]==s for x in seams) for s in statuses}
    require(sum(counts.values())==len(ps)-1)
    out=dict(schema="pocket.lattice.l16.partition_seam_audit.v1",scope="Explicit ordered same-root partitions; independently verified provided bytes on each side of each seam; no hidden bytes or source authority.",
        input_sha256=digest(req),root_sha256=root,target_start_offset=a,target_end_offset_exclusive=b,
        partition_count=len(ps),verified_receipt_count=np,missing_receipt_count=len(ps)-np,partitions=reports,seams=seams,seam_counts=counts,
        aggregate_requested_bytes=b-a,aggregate_covered_bytes=known,aggregate_unverified_bytes=unknown,full_range_digest_matches_committed_source_hash=True if full else None,
        all_partition_bytes_covered=complete,source_authenticity_verified=False,whole_source_verified=False,missing_bytes_recovered=False,raw_payload_disclosed=False,proof_synthesized=False)
    require(len(canon(out))+1<=MAX_OUTPUT);return out
def audit(req):
    return _audit(req,load_f())
def main():
    try:
        require(not sys.argv[1:]);F=load_f();raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        parser=F.E.D.c.B._dependency(check_disk=True)
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=parser._pairs,parse_int=parser._integer,parse_float=parser._bad_number,parse_constant=parser._bad_number)
        sys.stdout.buffer.write(canon(_audit(req,F))+b"\n");return 0
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,RecursionError,OverflowError,OSError):
        print('{"error":"INVALID_PARTITION_SEAM"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
