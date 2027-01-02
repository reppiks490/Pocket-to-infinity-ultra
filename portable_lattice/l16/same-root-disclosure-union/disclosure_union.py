"""Same-root coverage from explicitly provided verified synthetic disclosures."""
import hashlib,json,sys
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
def require(x):
    if not x:raise ValueError("INVALID_DISCLOSURE_UNION")
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def digest(v):return sha(canon(v))
def pins():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel;require(not p.is_symlink())
        with p.open("rb") as f:b=f.read(n+1)
        require(len(b)==n and sha(b)==h);out.append((p,b))
    return out
try:
    p,b=pins()[0];F=ModuleType("_l16_exact_F");F.__file__=str(p)
    exec(compile(b,str(p),"exec",dont_inherit=True),F.__dict__)
except (ValueError,ImportError,OSError,SyntaxError):
    if __name__=="__main__":print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
    raise
def exact(v,ks):require(type(v) is dict and set(v)==set(ks))
def audit(req):
    pins();exact(req,("expected_root","target","disclosures"));require(len(canon(req))<=MAX_INPUT)
    root=req["expected_root"];require(type(root) is str and len(root)==64 and all(c in "0123456789abcdef" for c in root))
    target=req["target"];exact(target,("range_id","start_offset","end_offset_exclusive"))
    a,b=target["start_offset"],target["end_offset_exclusive"]
    require(type(a) is int and type(b) is int and 0<=a<=b<=MAX_SOURCE)
    ds=req["disclosures"];require(type(ds) is list and 1<=len(ds)<=4)
    all_parts=[];coverage=[];receipts=[];header=None;selected_total=0
    for d in ds:
        exact(d,("cover_request","cover_receipt_sha256"));q=d["cover_request"]
        require(q["physical_request"]["operation"]=="verify" and q["physical_request"]["expected_root"]==root)
        require(canon(q["ranges"])==canon([target]))
        actual,out=F.qualify(d)  # actual E verifies D; F's exact fixed one-side independent raw slice reconstruction.
        require(actual["root_sha256"]==root and len(out)==1)
        proof=q["physical_request"]["proof"];h=(proof["source_sha256"],proof["total_bytes"],canon(proof["counts"]))
        if header is None:header=h
        require(header==h and b<=h[1])
        selected_total+=actual["selected_byte_count"];require(selected_total<=MAX_INPUT)
        x=next(iter(out.values()));require(x["query"]==target)
        all_parts.append(x["parts"]);coverage.append(x["covered"]);receipts.append(d["cover_receipt_sha256"])
    n=b-a
    require(sum(map(len,all_parts))<=256)
    cuts=sorted({0,n}|{e for ps in all_parts for u in ps for e in u[:2]})
    require(len(cuts)<=514)
    indexes=[0]*len(ds);hist=[0]*(len(ds)+1);runs=[];gaps=[];active=None;h=None
    def flush():
        nonlocal h,active
        if active is not None:
            runs.append(dict(start_offset=a+active[0],end_offset_exclusive=a+active[1],length=active[1]-active[0],sha256=h.hexdigest()))
            h=None;active=None
    for x,y in zip(cuts,cuts[1:]):
        slices=[]
        for i,ps in enumerate(all_parts):
            while indexes[i]<len(ps) and ps[indexes[i]][1]<=x:indexes[i]+=1
            if indexes[i]==len(ps):continue
            lo,hi,raw=ps[indexes[i]]
            if lo<=x<hi:
                require(y<=hi and len(raw)==hi-lo)
                slices.append(raw[x-lo:y-lo])
        k=len(slices);hist[k]+=y-x
        if not k:
            flush()
            if gaps and gaps[-1]["end_offset_exclusive"]==a+x:
                gaps[-1]["end_offset_exclusive"]=a+y;gaps[-1]["length"]+=y-x
            else:gaps.append(dict(start_offset=a+x,end_offset_exclusive=a+y,length=y-x))
            continue
        piece=slices[0];require(all(v==piece for v in slices[1:]))
        if active is None:active=[x,y];h=hashlib.sha256()
        else:require(active[1]==x);active[1]=y
        h.update(piece)
    flush()
    known=sum(hist[1:]);unknown=hist[0];require(known+unknown==n)
    disclosed=sum(coverage);require(disclosed==sum(i*k for i,k in enumerate(hist)))
    require(sum(i["length"] for i in runs)==known and sum(i["length"] for i in gaps)==unknown)
    rh=sha(b"") if n==0 else runs[0]["sha256"] if unknown==0 else None
    full=unknown==0 and a==0 and b==header[1]
    if full:require(rh==header[0])
    result=dict(schema="pocket.lattice.l16.same_root_disclosure_union.v1",scope="Explicit same-root absolute target; only supplied verified bytes, not proof synthesis or source authority.",input_sha256=digest(req),
                root_sha256=root,target_start_offset=a,target_end_offset_exclusive=b,disclosure_count=len(ds),cover_receipt_sha256s=receipts,per_disclosure_covered_bytes=coverage,
                requested_bytes=n,covered_bytes=known,unverified_bytes=unknown,duplicate_disclosed_bytes=disclosed-known,coverage_multiplicity_bytes=hist,
                covered_runs=runs,unverified_gaps=gaps,target_sha256=rh,status="empty_scope" if not n else "complete" if not unknown else "partial" if known else "none",
                full_range_digest_matches_committed_source_hash=True if full else None,source_authenticity_verified=False,missing_bytes_recovered=False,raw_payload_disclosed=False,proof_synthesized=False)
    require(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        s=F.E.D.c.B._dependency(check_disk=True)
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=s._pairs,parse_int=s._integer,parse_float=s._bad_number,parse_constant=s._bad_number)
        sys.stdout.buffer.write(canon(audit(req))+b"\n");return 0
    except (ValueError,TypeError,KeyError,OSError,RecursionError,OverflowError,IndexError,AttributeError):
        print('{"error":"INVALID_DISCLOSURE_UNION"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
