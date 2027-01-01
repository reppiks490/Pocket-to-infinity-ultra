"""Fixed two-detached-receipt coverage diagnostic; no new chain witness."""
import base64,hashlib,json,os,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PINS=(
("portable_lattice/l05/detached-payload-membership/membership_core.py",5014,"4d76e67cea47e21987af699d0f2b45a20d791015da853d812b6e9ec035fb3556"),
("portable_lattice/l05/detached-payload-membership/verify_witness.py",1216,"af3efdc91d8ac6ad27ace679dc43d40fe7ec00cdd311c046ff3dc401fafa62d0"))
MAX_INPUT=16*1024*1024
MAX_SIDE=8*1024*1024
MAX_OUTPUT=1024*1024
MAX_SEQUENCE=(1<<53)-1
MAX_PAYLOAD=64*1024
MAX_TOTAL=2*1024*1024
def require(ok):
    if not ok:raise ValueError("INVALID_DETACHED_SELECTION_OVERLAP")
def exact(x,keys):require(type(x) is dict and set(x)==set(keys))
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(canon(x))
def unique(pairs):
    out={}
    for k,v in pairs:require(k not in out);out[k]=v
    return out
def integer(t):
    require(t!="-0" and len(t)<=17);v=int(t);require(abs(v)<=MAX_SEQUENCE);return v
def forbidden(_):raise ValueError("INVALID_DETACHED_SELECTION_OVERLAP")
def parse(raw):return json.loads(raw.decode("utf8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=forbidden,parse_constant=forbidden)
def hex64(x):require(type(x) is str and len(x)==64 and all(c in "0123456789abcdef" for c in x));return x
def anchor(x):
    exact(x,("sequence","entry_sha256"));require(type(x["sequence"]) is int and 0<=x["sequence"]<=MAX_SEQUENCE);hex64(x["entry_sha256"]);return x
def pins():
    out=[]
    for rel,n,h in PINS:
        p=ROOT/rel
        try:
            require(not p.is_symlink())
            with p.open("rb") as f:b=f.read(n+1)
            require(len(b)==n and sha(b)==h)
        except (OSError,ValueError):raise RuntimeError("DEPENDENCY_MISMATCH") from None
        out.append((rel,b))
    return out
def evaluate(path,root,side,aa,tt):
    exact(side,("verification_request","verification_stdout_sha256"))
    q=side["verification_request"];pin=hex64(side["verification_stdout_sha256"])
    require(len(canon(q))<=MAX_SIDE)
    require(canon(anchor(q["expected_anchor"]))==canon(aa) and canon(anchor(q["expected_tip"]))==canon(tt))
    r=subprocess.run([sys.executable,"-I","-B",str(path)],input=canon(q),cwd=root,env={"PATH":os.defpath,"LC_ALL":"C","TZ":"UTC"},capture_output=True,timeout=30)
    require(r.returncode==0 and not r.stderr and len(r.stdout)<=MAX_OUTPUT and sha(r.stdout)==pin)
    report=parse(r.stdout);require(canon(report)+b"\n"==r.stdout)
    require(report["schema"]=="pocket.lattice.l05.detached_payload_verification.v1" and report["metadata_frame_chain_verified"] is True and report["custody_stdout_receipt_recomputed"] is False)
    require(report["source_authenticity_verified"] is False and report["missing_bytes_recovered"] is False)
    require(canon(report["anchor"])==canon(aa) and canon(report["tip"])==canon(tt))
    w=q["witness"];require(canon(w["anchor"])==canon(aa) and canon(w["tip"])==canon(tt) and digest(w)==q["expected_witness_sha256"]==report["witness_sha256"])
    # Revalidate selected supplied bytes independently of actual G receipt.
    lo,hi=aa["sequence"],tt["sequence"];require(0<hi-lo<=2048)
    rows=w["entries"];require(type(rows) is list and len(rows)==hi-lo)
    by={};prev=aa["entry_sha256"];ids=set();total=0
    entity=w["entity_id"]
    field=lambda s:len(s.encode("utf8")).to_bytes(4,"big")+s.encode("utf8")
    u=lambda n:n.to_bytes(8,"big")
    for n,row in enumerate(rows,lo+1):
        require(type(row["sequence"]) is int and row["sequence"]==n and row["revision_id"] not in ids)
        ids.add(row["revision_id"]);size=row["payload_length"];require(type(size) is int and 0<=size<=MAX_PAYLOAD)
        total+=size;require(total<=MAX_TOTAL and row["previous_entry_sha256"]==prev)
        h=sha(b"pocket.lattice.l05.payload-chain.v1\0"+field(entity)+u(n)+field(row["revision_id"])+u(size)+bytes.fromhex(row["payload_sha256"])+bytes.fromhex(prev))
        require(h==row["entry_sha256"]);prev=h;by[n]=row
    require(prev==tt["entry_sha256"] and report["coordinate_count"]==len(by) and report["declared_payload_bytes"]==total)
    sel=q["expected_selected_sequences"];require(type(sel) is list and 1<=len(sel)<=64 and all(type(i) is int and i in by for i in sel) and sel==sorted(set(sel)))
    require(sel==w["selected_sequences"]==report["selected_sequences"] and len(q["selected_payloads"])==len(sel))
    payload={}
    for i,p in zip(sel,q["selected_payloads"]):
        require(type(p["sequence"]) is int and p["sequence"]==i)
        s=p["payload_base64"];require(type(s) is str and len(s)<=4*((MAX_PAYLOAD+2)//3))
        raw=base64.b64decode(s,validate=True);require(base64.b64encode(raw).decode("ascii")==s)
        require(len(raw)==by[i]["payload_length"] and sha(raw)==by[i]["payload_sha256"]);payload[i]=raw
    size=sum(map(len,payload.values()))
    require(report["selected_payload_verified_count"]==len(sel) and report["hidden_payload_unverified_count"]==len(by)-len(sel))
    require(report["selected_verified_payload_bytes"]==size and report["hidden_declared_payload_bytes"]==total-size and report["all_payload_bytes_verified"] is (len(sel)==len(by)))
    return w,by,payload,total
def audit(req):
    exact(req,("left","right","expected_anchor","expected_tip"));require(len(canon(req))<=MAX_INPUT)
    aa=anchor(req["expected_anchor"]);tt=anchor(req["expected_tip"])
    source=pins()
    with tempfile.TemporaryDirectory(prefix="l05-overlap-") as tmp:
        root=Path(tmp)
        for rel,b in source:
            p=root/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        path=root/PINS[1][0]
        left,right=[evaluate(path,root,req[s],aa,tt) for s in ("left","right")]
    lw,lr,lp,total=left;rw,rr,rp,rtotal=right
    # Neither independently pinned receipt is a source-truth certificate.
    # Exact metadata skeleton must agree; C labels can differ (different
    # supplied provenance labels) without validating either underlying C.
    require(lw["entity_id"]==rw["entity_id"] and canon(lw["entries"])==canon(rw["entries"]) and total==rtotal)
    universe=set(lr);require(universe==set(rr))
    ls,rs=set(lp),set(rp);both=ls&rs;union=ls|rs
    require(all(lp[i]==rp[i] for i in both))
    groups=dict(both=both,left_only=ls-rs,right_only=rs-ls,neither=universe-union)
    counts={k:dict(coordinate_count=len(xs),declared_payload_bytes=sum(lr[i]["payload_length"] for i in xs)) for k,xs in groups.items()}
    require(sum(v["coordinate_count"] for v in counts.values())==len(universe) and sum(v["declared_payload_bytes"] for v in counts.values())==total)
    nbytes=sum(lr[i]["payload_length"] for i in union);duplicate=sum(len(lp[i]) for i in both)
    lbytes=sum(map(len,lp.values()));rbytes=sum(map(len,rp.values()))
    require(lbytes+rbytes==nbytes+duplicate and nbytes+counts["neither"]["declared_payload_bytes"]==total)
    result=dict(schema="pocket.lattice.l05.detached_selection_overlap.v1",
                scope="Same exact caller-pinned detached metadata window, mathematical selected-byte overlap accounting only; no new chain witness or source truth.",
                coverage=counts,declared_coordinate_count=len(universe),declared_payload_bytes=total,
                left_verified_count=len(ls),right_verified_count=len(rs),union_verified_count=len(union),
                left_verified_bytes=lbytes,right_verified_bytes=rbytes,union_verified_bytes=nbytes,
                duplicate_selected_copy_count=len(both),duplicate_selected_copy_bytes=duplicate,
                hidden_payload_unverified_count=len(universe-union),hidden_declared_payload_bytes=total-nbytes,
                all_declared_payload_coordinates_disclosed=len(union)==len(universe),
                custody_stdout_receipts_equal=lw["custody_stdout_sha256"]==rw["custody_stdout_sha256"],
                both_detached_receipts_recomputed=True,underlying_custody_receipts_recomputed=False,
                merged_witness_emitted=False,raw_payload_disclosed=False,source_authenticity_verified=False,missing_bytes_recovered=False)
    require(len(canon(result))+1<=MAX_OUTPUT);return result
def main():
    try:
        require(not sys.argv[1:]);raw=sys.stdin.buffer.read(MAX_INPUT+1);require(len(raw)<=MAX_INPUT)
        sys.stdout.buffer.write(canon(audit(parse(raw)))+b"\n");return 0
    except (ValueError,TypeError,KeyError,IndexError,RuntimeError,OverflowError,RecursionError,OSError,subprocess.TimeoutExpired):
        print('{"error":"INVALID_DETACHED_SELECTION_OVERLAP"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
