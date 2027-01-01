"""Exact custody handoffs between independently qualified ordered windows."""
import hashlib,json,re,sys
from pathlib import Path
from types import ModuleType
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l16/partition-seam-audit/partition_seam.py",9624,"35e39a1fc3d0d73d214aaf78e352de6003844ba5d6bb529c0e47555d7b6e6962"),
("portable_lattice/l16/cross-root-byte-concordance/cross_root_concordance.py",10467,"5be1ae23823365696301a9e1067f2de6ef8f5671abee629421ce987ccfc44c92"),
("portable_lattice/l16/byte-range-cover/byte_range_cover.py",11509,"5f0790d37daf89369a9bd1aefe2c0532711ba4a4cdac26d6983e9115e3c3d8b7"),
("portable_lattice/l16/physical-line-proof/physical_proof.py",11216,"1817d508bbb95de10e315d2b0095fd7b85f63ff15a657f85fe31098e5d1c8f84"),
("portable_lattice/l16/checkpoint-consensus/checkpoint_consensus.py",11117,"1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7"),
("portable_lattice/l16/stream-resume/stream_resume.py",9453,"88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0"),
("portable_lattice/l16/chunk-stream/stream_quarantine.py",6403,"9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d"),
("portable_lattice/l16/quarantine.py",4694,"7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"))
MAX_INPUT=32*1024*1024+8192
MAX_H_INPUT=8*1024*1024
MAX_OUTPUT=1024*1024
MAX_SOURCE=2*1024*1024
STATES=("physical_line_boundary","interior_line","interior_crlf","withheld_left","withheld_right","withheld_both")
class PinError(ValueError):pass
def require(v):
    if not v:raise ValueError("INVALID_MULTI_WINDOW_CUSTODY")
def exact(v,keys):require(type(v) is dict and set(v)==set(keys))
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def pin(v):return type(v) is str and re.fullmatch("[0-9a-f]{64}",v) is not None
def pins():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        if p.is_symlink():raise PinError("DEPENDENCY_MISMATCH")
        try:
            with p.open("rb") as f:b=f.read(n+1)
        except OSError:raise PinError("DEPENDENCY_MISMATCH") from None
        if len(b)!=n or hashlib.sha256(b).hexdigest()!=h:raise PinError("DEPENDENCY_MISMATCH")
        out.append((p,b))
    return out
def load_h():
    p,b=pins()[0];h=ModuleType("_l16_exact_H");h.__file__=str(p)
    exec(compile(b,str(p),"exec",dont_inherit=True),h.__dict__)
    return h
def endpoint(part,k):
    lo,hi,frags,data=part
    if not lo<=k<hi:return None
    for frag,(x,y,raw) in zip(frags,data):
        if lo+x<=k<lo+y:
            require(frag["start_offset"]==lo+x and frag["end_offset_exclusive"]==lo+y and len(raw)==y-x)
            return frag["line"],raw[k-lo-x]
    return None
def seam(left,right,k,lines):
    # Only use clipped adjacency within each own partition. Full-line
    # metadata across custody receipts checks consistency, not coverage.
    l=endpoint(left,k-1);r=endpoint(right,k)
    if l is None or r is None:
        status="withheld_both" if l is None and r is None else "withheld_left" if l is None else "withheld_right"
    elif l[0]==r[0]:
        x,y,m,raw=lines[l[0]]
        require(x<k<y and raw[k-1-x]==l[1] and raw[k-x]==r[1] and l[1]!=10)
        status="interior_crlf" if l[1]==13 and r[1]==10 else "interior_line"
    else:
        x,y,m,raw=lines[l[0]];u,v,n,other=lines[r[0]]
        require(l[0]+1==r[0] and y==k==u and l[1]==10 and m["terminated_by_lf"] and raw[-1]==l[1] and other[0]==r[1])
        status="physical_line_boundary"
    return dict(status=status,left_present=l is not None,right_present=r is not None)
def global_geometry(lines,header):
    _,total,counts=header;ordered=sorted(lines)
    require(len(ordered)<=counts["lines"] and sum(lines[k][2]["status"]=="accepted" for k in ordered)<=counts["accepted"] and sum(lines[k][2]["status"]=="rejected" for k in ordered)<=counts["rejected"])
    for k in ordered:
        a,b,m,raw=lines[k];require(type(k) is int and 1<=k<=counts["lines"] and m["line"]==k and 0<=a<b<=total and len(raw)==b-a)
    for u,v in zip(ordered,ordered[1:]):
        a,b,_,_=lines[u];c,d,_,_=lines[v]
        require(c>=b and c-b>=v-u-1)
        if v==u+1:require(c==b)
def _audit(req,H,F):
    pins();exact(req,("expected_root","expected_range","windows"));require(len(canon(req))<=MAX_INPUT)
    root=req["expected_root"];require(pin(root))
    ex=req["expected_range"];exact(ex,("start_offset","end_offset_exclusive"))
    a,b=ex["start_offset"],ex["end_offset_exclusive"]
    require(type(a) is int and type(b) is int and 0<=a<b<=MAX_SOURCE)
    windows=req["windows"];require(type(windows) is list and 2<=len(windows)<=4)
    header=None;lines={};allparts=[];reports=[];gaps=[];declared=0;known=0;total_selected=0;cursor=a;internal_counts=dict.fromkeys(STATES,0)
    for i,w in enumerate(windows,1):
        exact(w,("seam_request","seam_receipt_sha256"));q=w["seam_request"];receipt=w["seam_receipt_sha256"];require(pin(receipt))
        require(type(q) is dict and len(canon(q))<=MAX_H_INPUT and q["expected_root"]==root)
        r=H.audit(q);require(digest(r)==receipt and r["input_sha256"]==digest(q) and r["root_sha256"]==root and r["schema"]=="pocket.lattice.l16.partition_seam_audit.v1")
        require(all(r[k] is False for k in ("source_authenticity_verified","whole_source_verified","missing_bytes_recovered","raw_payload_disclosed","proof_synthesized")))
        lo,hi=q["target"]["start_offset"],q["target"]["end_offset_exclusive"]
        require(type(lo) is int and type(hi) is int and cursor<=lo<hi<=b and r["target_start_offset"]==lo and r["target_end_offset_exclusive"]==hi)
        if cursor<lo:gaps.append(dict(start_offset=cursor,end_offset_exclusive=lo,length=lo-cursor))
        cursor=hi;declared+=hi-lo
        parts=[];pknown=0
        for p,expected in zip(q["partitions"],r["partitions"]):
            z=p["range"];x,y=z["start_offset"],z["end_offset_exclusive"];d=p["disclosure"]
            if d is None:
                require(expected["receipt_status"]=="missing" and expected["covered_bytes"]==0)
                frags=[];data=[];n=0
            else:
                cr=d["cover_request"];physical=cr["physical_request"];proof=physical["proof"]
                require(physical["expected_root"]==root and canon(cr["ranges"])==canon([z]))
                er,rd=F.qualify(d);require(er["root_sha256"]==root and len(rd)==1)
                h=(proof["source_sha256"],proof["total_bytes"],proof["counts"])
                if header is None:header=h
                require(h==header and b<=h[1])
                ls,size=F.selected(physical);require(size==er["selected_byte_count"]);total_selected+=size;require(total_selected<=MAX_INPUT)
                for l,u,m,raw in ls:
                    k=m["line"];v=(l,u,m,raw)
                    if k in lines:require(lines[k]==v)
                    else:lines[k]=v
                xr=rd[z["range_id"]];data=xr["parts"];frags=er["ranges"][0]["verified_fragments"];n=xr["covered"]
                require(xr["query"]==z and len(data)==len(frags) and n==sum(v-u for u,v,_ in data))
                require(expected["receipt_status"]=="verified" and expected["cover_receipt_sha256"]==d["cover_receipt_sha256"])
            require(expected["start_offset"]==x and expected["end_offset_exclusive"]==y and expected["covered_bytes"]==n and expected["unverified_bytes"]==y-x-n)
            pknown+=n;parts.append((x,y,frags,data))
        require(len(parts)==len(q["partitions"])==len(r["partitions"])==r["partition_count"] and pknown==r["aggregate_covered_bytes"] and hi-lo-pknown==r["aggregate_unverified_bytes"])
        require(r["aggregate_requested_bytes"]==hi-lo)
        counts=dict.fromkeys(STATES,0)
        for j,(u,v) in enumerate(zip(parts,parts[1:]),1):
            k=u[1];require(k==v[0])
            s=seam(u,v,k,lines)
            require(r["seams"][j-1]==dict(seam_ordinal=j,offset=k,**s));counts[s["status"]]+=1
        require(len(r["seams"])==len(parts)-1 and counts==r["seam_counts"])
        for k,n in counts.items():internal_counts[k]+=n
        allparts.append(parts);known+=pknown
        reports.append(dict(window_ordinal=i,start_offset=lo,end_offset_exclusive=hi,seam_receipt_sha256=receipt,partition_count=len(parts),covered_bytes=pknown,unverified_bytes=hi-lo-pknown,internal_seam_counts=counts))
    if cursor<b:gaps.append(dict(start_offset=cursor,end_offset_exclusive=b,length=b-cursor))
    require(header is not None and b<=header[1] and sum(len(p[3]) for ps in allparts for p in ps)<=1024)
    global_geometry(lines,header)
    handoffs=[];handoff_counts=dict.fromkeys((*STATES,"undeclared_gap"),0)
    for i,(lhs,rhs) in enumerate(zip(allparts,allparts[1:]),1):
        k=lhs[-1][1];j=rhs[0][0]
        if k<j:status=dict(status="undeclared_gap",left_present=None,right_present=None)
        else:require(k==j);status=seam(lhs[-1],rhs[0],k,lines)
        handoff_counts[status["status"]]+=1
        handoffs.append(dict(handoff_ordinal=i,left_window_end_offset=k,right_window_start_offset=j,undeclared_gap_bytes=j-k,**status))
    unknown=declared-known;missing=sum(x["length"] for x in gaps)
    require(known>=0 and unknown>=0 and missing>=0 and known+unknown+missing==b-a and sum(handoff_counts.values())==len(windows)-1)
    complete=unknown==missing==0
    full=complete and a==0 and b==header[1]
    if full:
        h=hashlib.sha256();pos=a
        # Incremental hash on actual verified clips, never unknown bytes.
        for ps in allparts:
            for lo,hi,_,data in ps:
                for x,y,raw in data:
                    require(lo+x==pos and len(raw)==y-x);h.update(raw);pos=lo+y
        require(pos==b and h.hexdigest()==header[0])
    out=dict(schema="pocket.lattice.l16.multi_window_seam_custody.v1",scope="Independently receipt-bound ordered same-root custody windows. Undeclared gaps differ from declared withheld coverage. No hidden byte or source authenticity.",
        request_sha256=digest(req),root_sha256=root,expected_start_offset=a,expected_end_offset_exclusive=b,expected_bytes=b-a,declared_window_count=len(windows),declared_window_bytes=declared,
        covered_bytes=known,within_window_unverified_bytes=unknown,undeclared_gap_bytes=missing,undeclared_gaps=gaps,windows=reports,internal_seam_counts=internal_counts,handoffs=handoffs,handoff_counts=handoff_counts,
        all_expected_bytes_covered=complete,full_range_digest_matches_committed_source_hash=True if full else None,
        source_authenticity_verified=False,whole_source_verified=False,missing_bytes_recovered=False,raw_payload_disclosed=False,proof_synthesized=False)
    require(len(canon(out))+1<=MAX_OUTPUT);return out
def audit(req):
    H=load_h();return _audit(req,H,H.load_f())
def main():
    try:
        require(not sys.argv[1:]);H=load_h();F=H.load_f();raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        parser=F.E.D.c.B._dependency(check_disk=True)
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=parser._pairs,parse_int=parser._integer,parse_float=parser._bad_number,parse_constant=parser._bad_number)
        sys.stdout.buffer.write(canon(_audit(req,H,F))+b"\n");return 0
    except PinError:
        print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);return 2
    except (ValueError,TypeError,KeyError,AttributeError,IndexError,RecursionError,OverflowError,OSError):
        print('{"error":"INVALID_MULTI_WINDOW_CUSTODY"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
