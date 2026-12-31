"""L16 exact physical line membership after full same-source checkpoint consensus."""
import base64,binascii,hashlib,json,sys,types
from pathlib import Path
BASE=Path(__file__).resolve().parent.parent
C_PIN="1e8cada1780367cd7fd471ceaeb02090ad3e5a3484aaea2c3601ce4691ab49a7"
B_PIN="88e3b9738787dd3783e1f3c6ef8b241e8bf662b90a8def5d500ccca0ed2c15a0"
A_PIN="9ff18bcfa6cbbc21635a06cb04b23c9db17de11fc3363837a3194747ebbc7c0d"
ROOT_PIN="7a2b8adf7b84f3d2524ff91167b00931bce8c7445e5af7b178d98ad2e25e5bd0"
MAX_INPUT=16*1024*1024
MAX_SOURCE=2*1024*1024
MAX_LINES=10000
MAX_SELECTED=64
MAX_FRONTIER=896
MAX_OUTPUT=1024*1024
DOMAIN=b"L16-PHYSICAL-LINE-v1\0"
PROOF_FIELDS=("schema","root_sha256","source_sha256","total_bytes","counts","selected_lines","siblings")
REASONS={"line_too_long","record_too_large","blank_line","invalid_utf8","nesting_too_deep","invalid_json","not_object","too_many_fields","non_scalar","invalid_unicode","duplicate_key","nonfinite_number","number_too_long"}
def pin(p,n,h):
    with p.open("rb") as f:b=f.read(n+1)
    if len(b)!=n or hashlib.sha256(b).hexdigest()!=h:raise ValueError()
    return b
c_path=BASE/"checkpoint-consensus"/"checkpoint_consensus.py"
try:
    root=pin(BASE/"quarantine.py",4694,ROOT_PIN)
    a=pin(BASE/"chunk-stream"/"stream_quarantine.py",6403,A_PIN)
    b=pin(BASE/"stream-resume"/"stream_resume.py",9453,B_PIN)
    cb=pin(c_path,11117,C_PIN)
except (OSError,ValueError):
    print('{"error":"DEPENDENCY_MISMATCH"}',file=sys.stderr);raise SystemExit(2)
c=types.ModuleType("reviewed_checkpoint_consensus");c.__file__=str(c_path)
exec(compile(cb,str(c_path),"exec",dont_inherit=True),c.__dict__)
del root,a,b,cb
def check(v):
    if not v:raise ValueError("INVALID_INPUT")
def keys(v,k):check(type(v) is dict and set(v)==set(k))
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def rawsha(b):return hashlib.sha256(b).hexdigest()
def digest(v):return rawsha(canon(v))
def hexbytes(v):
    check(type(v) is str and len(v)==64 and all(k in "0123456789abcdef" for k in v));return bytes.fromhex(v)
def integer(x,lo,hi):
    check(type(x) is int and lo<=x<=hi);return x
def u(x):return x.to_bytes(8,"big")
def frame(v):return u(len(v))+v
def h(tag,*xs):return hashlib.sha256(DOMAIN+tag+b"\0"+b"".join(xs)).digest()
def leaf(m):
    reason=m.get("reason","").encode("utf-8","strict")
    return h(b"line",u(m["line"]),u(m["offset"]),u(m["length"]),hexbytes(m["sha256"]),
             b"A" if m["status"]=="accepted" else b"R",frame(reason),b"\1" if m["terminated_by_lf"] else b"\0")
def parent(level,index,left,right=None):
    return h(b"odd",u(level),u(index),left) if right is None else h(b"pair",u(level),u(index),left,right)
def root_hash(source,total,counts,tree):
    return h(b"root",hexbytes(source),u(total),u(counts["lines"]),u(counts["accepted"]),u(counts["rejected"]),tree).hex()
def levels(meta):
    out=[[leaf(m) for m in meta]]
    while len(out[-1])>1:
        v=out[-1];level=len(out)
        out.append([parent(level,i//2,v[i],v[i+1] if i+1<len(v) else None) for i in range(0,len(v),2)])
    return out
def frontier(n,indices):
    known=set(indices);coords=[];width=n;level=0
    while width>1:
        parents={i//2 for i in known}
        for j in sorted(parents):
            for i in (2*j,2*j+1):
                if i<width and i not in known:coords.append((level,i))
        known=parents;width=(width+1)//2;level+=1
    check(len(coords)<=MAX_FRONTIER);return sorted(coords)
def decode(s,maximum):
    check(type(s) is str and len(s)<=4*((maximum+2)//3))
    try:b=base64.b64decode(s,validate=True)
    except (ValueError,binascii.Error):raise ValueError("INVALID_INPUT") from None
    check(len(b)<=maximum and base64.b64encode(b).decode("ascii")==s)
    return b
def metadata(raw):
    # Actual original root quarantine on whole supplied source, independently
    # slice exact physical LF boundaries and reconcile full metadata with C.
    q=c.MONOLITHIC.quarantine(raw)
    check(q["input_sha256"]==rawsha(raw))
    byline={}
    for status in ("accepted","rejected"):
        for row in q[status]:
            check(row["line"] not in byline);byline[row["line"]]=(status,row)
    out=[];start=0
    while start<len(raw):
        cut=raw.find(b"\n",start);end=len(raw) if cut<0 else cut+1
        line=len(out)+1;part=raw[start:end];status,r=byline[line]
        check(rawsha(part)==r["sha256"])
        m=dict(line=line,offset=start,length=len(part),sha256=r["sha256"],status=status,terminated_by_lf=part.endswith(b"\n"))
        if status=="rejected":m["reason"]=r["reason"]
        out.append(m);start=end
    check(len(out)==len(byline)==q["counts"]["lines"] and start==len(raw))
    return q["counts"],out
def prove(req):
    keys(req,("operation","consensus_request","consensus_receipt_sha256","expected_root","selected_ordinals"))
    q=req["consensus_request"];report=c.audit(q)
    check(type(req["consensus_receipt_sha256"]) is str and req["consensus_receipt_sha256"]==digest(report))
    raw=decode(q["source_base64"],MAX_SOURCE)
    counts,meta=metadata(raw);source=rawsha(raw)
    check(source==report["source_sha256"]==q["source_sha256"] and len(raw)==report["total_bytes"] and counts==report["counts"])
    check(canon(meta)==canon(report["line_inventory"]) and digest(meta)==report["line_inventory_sha256"])
    ords=req["selected_ordinals"];n=counts["lines"]
    check(type(ords) is list and len(ords)<=MAX_SELECTED)
    check(all(type(i) is int and 1<=i<=n for i in ords) and len(ords)==len(set(ords)) and bool(ords)==bool(n))
    ords=sorted(ords);tree=levels(meta)
    commitment=root_hash(source,len(raw),counts,tree[-1][0] if n else h(b"empty"))
    check(type(req["expected_root"]) is str and req["expected_root"]==commitment)
    coords=frontier(n,[i-1 for i in ords])
    proof=dict(schema="l16-physical-line-proof-v1",root_sha256=commitment,source_sha256=source,total_bytes=len(raw),counts=counts,
               selected_lines=[meta[i-1] for i in ords],siblings=[dict(level=l,index=i,sha256=tree[l][i].hex()) for l,i in coords])
    return dict(schema="l16-physical-line-proof-receipt-v1",proof=proof,proof_sha256=digest(proof),consensus_receipt_sha256=digest(report),
                selected_count=len(ords),supplied_source_consensus_verified=True,source_authenticity_verified=False,raw_payload_disclosed=False)
def verify(req):
    keys(req,("operation","expected_root","proof","selected_raw_lines"));p=req["proof"];keys(p,PROOF_FIELDS)
    check(p["schema"]=="l16-physical-line-proof-v1" and hexbytes(req["expected_root"])==hexbytes(p["root_sha256"]))
    hexbytes(p["source_sha256"]);total=integer(p["total_bytes"],0,MAX_SOURCE)
    counts=p["counts"];keys(counts,("lines","accepted","rejected"))
    n=integer(counts["lines"],0,MAX_LINES);acc=integer(counts["accepted"],0,n);rej=integer(counts["rejected"],0,n)
    check(n==acc+rej and (n==0)==(total==0) and total>=n)
    if n==0:check(p["source_sha256"]==rawsha(b""))
    selected=p["selected_lines"];raw_lines=req["selected_raw_lines"]
    check(type(selected) is list and type(raw_lines) is list and len(selected)==len(raw_lines)<=MAX_SELECTED and bool(selected)==bool(n))
    previous=0;prev_end=0;known={};selected_acc=selected_rej=total_selected=0
    for m,wire in zip(selected,raw_lines):
        check(type(m) is dict and m.get("status") in ("accepted","rejected"))
        fields={"line","offset","length","sha256","status","terminated_by_lf"}
        if m["status"]=="rejected":fields.add("reason");check(type(m.get("reason")) is str and m["reason"] in REASONS)
        keys(m,fields);keys(wire,("line","base64"))
        ordinal=integer(m["line"],1,n);check(ordinal>previous and type(wire["line"]) is int and wire["line"]==ordinal)
        offset=integer(m["offset"],0,total);length=integer(m["length"],1,total)
        end=offset+length;check(end<=total and offset>=ordinal-1 and total-end>=n-ordinal)
        if ordinal==1:check(offset==0)
        if ordinal==n:check(end==total)
        check(offset>=prev_end and offset-prev_end>=ordinal-previous-1)
        if ordinal==previous+1:check(offset==prev_end)
        check(type(m["terminated_by_lf"]) is bool and (ordinal==n or m["terminated_by_lf"]))
        total_selected+=length;check(total_selected<=MAX_SOURCE)
        raw=decode(wire["base64"],length)
        check(len(raw)==length and raw and b"\n" not in raw[:-1] and raw.endswith(b"\n")==m["terminated_by_lf"] and rawsha(raw)==m["sha256"])
        # Exact original root classifies disclosed bytes as one physical
        # line; no hidden bytes or other source rows need to be provided.
        q=c.MONOLITHIC.quarantine(raw);check(q["counts"]["lines"]==1)
        if m["status"]=="accepted":
            check(q["counts"]["accepted"]==1 and q["accepted"][0]["sha256"]==m["sha256"]);selected_acc+=1
        else:
            check(q["counts"]["rejected"]==1 and q["rejected"][0]["sha256"]==m["sha256"] and q["rejected"][0]["reason"]==m["reason"]);selected_rej+=1
        known[ordinal-1]=leaf(m);previous=ordinal;prev_end=end
    check(selected_acc<=acc and selected_rej<=rej)
    coords=frontier(n,list(known));siblings=p["siblings"]
    check(type(siblings) is list and len(siblings)==len(coords))
    supplied={}
    for row,(l,i) in zip(siblings,coords):
        keys(row,("level","index","sha256"));check(type(row["level"]) is int and type(row["index"]) is int and (row["level"],row["index"])==(l,i))
        supplied[l,i]=hexbytes(row["sha256"])
    width=n;level=0
    while width>1:
        nxt={}
        for j in sorted({i//2 for i in known}):
            i=2*j;left=known[i] if i in known else supplied[level,i]
            right=None if i+1>=width else known[i+1] if i+1 in known else supplied[level,i+1]
            nxt[j]=parent(level+1,j,left,right)
        known=nxt;level+=1;width=(width+1)//2
    check(set(known)==({0} if n else set()))
    check(root_hash(p["source_sha256"],total,counts,known[0] if n else h(b"empty"))==req["expected_root"])
    return dict(schema="l16-physical-line-verification-v1",verified=True,root_sha256=req["expected_root"],
                proof_sha256=digest(p),selected_count=len(selected),selected_accepted=selected_acc,selected_rejected=selected_rej,
                selected_byte_count=total_selected,whole_source_verified=False,source_authenticity_verified=False,raw_payload_disclosed=False)
def main():
    try:
        check(len(sys.argv)==1)
        raw=sys.stdin.buffer.read(MAX_INPUT+1);check(len(raw)<=MAX_INPUT)
        s=c.B._dependency(check_disk=True)
        req=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=s._pairs,parse_int=s._integer,parse_float=s._bad_number,parse_constant=s._bad_number)
        check(type(req) is dict)
        if req.get("operation")=="prove":res=prove(req)
        elif req.get("operation")=="verify":res=verify(req)
        else:raise ValueError("INVALID_INPUT")
        out=canon(res)+b"\n";check(len(out)<=MAX_OUTPUT);sys.stdout.buffer.write(out);return 0
    except (ValueError,TypeError,UnicodeError,KeyError,OverflowError,RecursionError,OSError):
        print('{"error":"INVALID_INPUT"}',file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
