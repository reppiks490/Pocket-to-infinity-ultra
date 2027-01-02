"""Original binary framing and fixed detached skeleton checks, no source lookup."""
import base64,hashlib,json,struct
MAX_SEQUENCE=(1<<53)-1
MAX_PAYLOAD=64*1024
MAX_TOTAL=2*1024*1024
MAX_ROWS=2048
MAX_SELECTED=64
MAX_WITNESS=4*1024*1024
def require(x):
    if not x:raise ValueError("INVALID_DETACHED_MEMBERSHIP")
def exact(x,keys):require(type(x) is dict and set(x)==set(keys))
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    out={}
    for k,v in pairs:require(k not in out);out[k]=v
    return out
def integer(s):
    require(s!="-0" and len(s)<=17);n=int(s);require(abs(n)<=MAX_SEQUENCE);return n
def nope(_):raise ValueError("INVALID_DETACHED_MEMBERSHIP")
def parse(raw):return json.loads(raw.decode("utf8","strict"),object_pairs_hook=unique,parse_int=integer,parse_float=nope,parse_constant=nope)
def hex64(x):require(type(x) is str and len(x)==64 and all(c in "0123456789abcdef" for c in x));return x
def label(x):
    require(type(x) is str and bool(x.strip()) and len(x)<=256 and not any(0xd800<=ord(c)<=0xdfff for c in x));return x
def number(x,lo=0,hi=MAX_SEQUENCE):require(type(x) is int and lo<=x<=hi);return x
def anchor(x):
    exact(x,("sequence","entry_sha256"));number(x["sequence"]);hex64(x["entry_sha256"]);return x
def decode(x):
    require(type(x) is str and len(x)<=4*((MAX_PAYLOAD+2)//3))
    b=base64.b64decode(x,validate=True)
    require(len(b)<=MAX_PAYLOAD and base64.b64encode(b).decode("ascii")==x);return b
def frame(entity,seq,rid,size,digest,previous):
    # Original L05-A domain and binary framing, independently implemented
    # using declared payload hash/length (hidden bytes not read or verified).
    def field(s):
        v=s.encode("utf8");return struct.pack(">I",len(v))+v
    return sha(b"pocket.lattice.l05.payload-chain.v1\0"+field(entity)+struct.pack(">Q",seq)+field(rid)+struct.pack(">Q",size)+bytes.fromhex(digest)+bytes.fromhex(previous))
def selection(raw,lo,hi):
    require(type(raw) is list and 1<=len(raw)<=MAX_SELECTED)
    for n in raw:number(n,lo+1,hi)
    require(len(set(raw))==len(raw));return sorted(raw)
def validate(w,aa,tt,selected):
    exact(w,("schema","entity_id","anchor","tip","custody_stdout_sha256","selected_sequences","entries"))
    require(w["schema"]=="pocket.lattice.l05.detached_payload_witness.v1" and len(canon(w))<=MAX_WITNESS)
    require(anchor(w["anchor"])==anchor(aa) and anchor(w["tip"])==anchor(tt))
    lo,hi=aa["sequence"],tt["sequence"];require(0<hi-lo<=MAX_ROWS)
    e=label(w["entity_id"]);hex64(w["custody_stdout_sha256"])
    sel=selection(selected,lo,hi);require(selection(w["selected_sequences"],lo,hi)==sel and w["selected_sequences"]==sel and selected==sel)
    rows=w["entries"];require(type(rows) is list and len(rows)==hi-lo)
    prev=aa["entry_sha256"];ids=set();total=0;by={}
    for i,r in enumerate(rows,lo+1):
        exact(r,("sequence","revision_id","payload_length","payload_sha256","previous_entry_sha256","entry_sha256"))
        require(number(r["sequence"],lo+1,hi)==i)
        rid=label(r["revision_id"]);require(rid not in ids);ids.add(rid)
        size=number(r["payload_length"],0,MAX_PAYLOAD);total+=size;require(total<=MAX_TOTAL)
        d=hex64(r["payload_sha256"]);p=hex64(r["previous_entry_sha256"]);h=hex64(r["entry_sha256"])
        require(p==prev and frame(e,i,rid,size,d,p)==h);prev=h;by[i]=r
    require(prev==tt["entry_sha256"]);return by,total
def verify(q):
    exact(q,("witness","expected_witness_sha256","expected_anchor","expected_tip","expected_selected_sequences","selected_payloads"))
    w=q["witness"];h=hex64(q["expected_witness_sha256"]);require(sha(canon(w))==h)
    aa=anchor(q["expected_anchor"]);tt=anchor(q["expected_tip"]);sel=q["expected_selected_sequences"]
    by,total=validate(w,aa,tt,sel)
    supplied=q["selected_payloads"];require(type(supplied) is list and len(supplied)==len(sel))
    verified=0
    for n,x in zip(sel,supplied):
        exact(x,("sequence","payload_base64"));require(number(x["sequence"],aa["sequence"]+1,tt["sequence"])==n)
        b=decode(x["payload_base64"]);r=by[n];require(len(b)==r["payload_length"] and sha(b)==r["payload_sha256"])
        verified+=len(b)
    hidden=len(by)-len(sel);require(verified<=total)
    return dict(schema="pocket.lattice.l05.detached_payload_verification.v1",witness_sha256=h,anchor=aa,tip=tt,
                coordinate_count=len(by),selected_payload_verified_count=len(sel),hidden_payload_unverified_count=hidden,
                declared_payload_bytes=total,selected_verified_payload_bytes=verified,hidden_declared_payload_bytes=total-verified,
                all_payload_bytes_verified=hidden==0,selected_sequences=sel,metadata_frame_chain_verified=True,
                custody_stdout_receipt_recomputed=False,source_authenticity_verified=False,immutability_verified=False,
                missing_bytes_recovered=False,raw_payload_disclosed=False)
