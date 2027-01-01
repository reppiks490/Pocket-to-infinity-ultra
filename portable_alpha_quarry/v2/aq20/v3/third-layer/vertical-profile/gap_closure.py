"""Fixed two-snapshot CSV part coverage comparison; no original stream recovery."""
import base64,hashlib,io,json,pathlib,sys,types
PINS={"pinned_recovery_preview.py":"1fd35dace2900382d39139d51e4518086d2d253ebdefc40edca6ccec7e31f819",
      "pinned_split_custody.py":"a2c5df1a22594ebb0f3e211d0b501093fcc56185bc2a2538ae20ce82f616b0d5",
      "pinned_csvqa.py":"2201696447b9d0ebb255f3c72ca5aaf0168bb1c7906937836d389c01d8689e14"}
PARENT="97089ad923500a1a2609c66c170b9e14c452b9f8"
MAX_INPUT=4194304
MAX_SNAPSHOT_BYTES=1048576
MAX_FRAMES=256
FIELDS=("rows","width_mismatch","numeric_cells","missing","nonfinite","invalid_numeric","parse_anomalies","encoding_anomalies","limit_anomalies","parts","bytes")
class Refusal(ValueError):
    def __init__(self,c,detail=None):self.c=c;self.detail=detail
def fail(c,detail=None):raise Refusal(c,detail)
def compact(o):return json.dumps(o,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode("ascii")
def line(o):return compact(o)+b"\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:fail("duplicate_json_key")
        d[k]=v
    return d
def exact(obj,fields,reason):
    if type(obj) is not dict or set(obj)!=set(fields):fail(reason)
def fixed():
    base=pathlib.Path(__file__).resolve().parent;raws={}
    for name,digest in PINS.items():
        path=base/name
        with path.open("rb") as f:b=f.read(32769)
        if len(b)>32768 or sha(b)!=digest:fail("source_pin")
        raws[name]=b
    b=types.ModuleType("reviewed_AQ03_B")
    b.__file__=str(base/"pinned_recovery_preview.py")
    exec(compile(raws["pinned_recovery_preview.py"],"<reviewed-AQ03-B>","exec"),b.__dict__)
    a=types.ModuleType("reviewed_AQ03_A");a.__file__=str(base/"pinned_split_custody.py")
    exec(compile(raws["pinned_split_custody.py"],"<reviewed-AQ03-A>","exec"),a.__dict__)
    return b,a
def supplied(frames):
    if type(frames) is not list or len(frames)>MAX_FRAMES:fail("snapshot_frame_count")
    out=[];total=0
    for f in frames:
        exact(f,("ordinal","data_b64"),"frame_schema")
        i=f["ordinal"];raw=f["data_b64"]
        if type(i) is not int or not 1<=i<=2147483647 or type(raw) is not str:fail("frame_schema")
        if len(raw)>4*((MAX_SNAPSHOT_BYTES+2)//3):fail("snapshot_bytes_limit")
        try:b=base64.b64decode(raw,validate=True)
        except (ValueError,UnicodeError):fail("frame_base64")
        if base64.b64encode(b).decode("ascii")!=raw:fail("frame_base64")
        if not b:fail("frame_empty")
        total+=len(b)
        if total>MAX_SNAPSHOT_BYTES:fail("snapshot_bytes_limit")
        out.append((i,b))
    return out
def frame(i,b):return line({"ordinal":i,"bytes":len(b)})+b
def run_preview(b,m,pin,parts,which):
    wire=line({"schema":"AQ03-V3-recovery-preview-1","manifest_sha256":pin,"manifest":m})+b"".join(frame(i,raw) for i,raw in parts)
    r=b.preview(io.BytesIO(wire))
    if r["status"]=="refused" or r["verified_subset"] is None:fail("preview_refused",{"snapshot":which,"reason":r["reason"]})
    if r["manifest_sha256"]!=pin or not r["manifest_anchor_matched"] or r["whole_stream_verified"] or r["whole_stream_aggregate"] is not None or r["joined"] is not None:fail("preview_contract")
    return r,sha(compact(r))
def verified(r):
    out={}
    for f in r["frames"]:
        if f["disposition"]!="verified":continue
        i=f["ordinal"]
        if i in out:fail("preview_duplicate_valid")
        out[i]=f
    if sorted(out)!=r["valid_ordinals"]:fail("preview_ordinal_contract")
    return out
def quality(f):
    logical=f["logical"]
    if not logical or not logical["complete"]:fail("preview_logical_contract")
    return {k:logical[k] if k not in ("parts","bytes") else (1 if k=="parts" else f["raw_bytes"]) for k in FIELDS}
def totals(group,selected):
    out={k:0 for k in FIELDS}
    for i in selected:
        for k,v in quality(group[i]).items():out[k]+=v
    return out
def same_part(a,b):
    return all(a[k]==b[k] for k in ("ordinal","raw_bytes","raw_sha256","logical_chunks_sha256","logical"))
def status(r,i):
    if i in r["valid_ordinals"]:return "verified"
    if i in r["missing_ordinals"]:return "missing"
    if i in r["quarantined_ordinals"]:return "quarantined"
    fail("preview_ordinal_contract")
def audit(req):
    exact(req,("schema","manifest","manifest_sha256","before","after"),"request_schema")
    if req["schema"]!="AQ03-V3-gap-closure-1":fail("request_schema")
    before=supplied(req["before"]);after=supplied(req["after"]);m=req["manifest"];pin=req["manifest_sha256"]
    b,a=fixed()
    br,bh=run_preview(b,m,pin,before,"before")
    ar,ah=run_preview(b,m,pin,after,"after")
    bv=verified(br);av=verified(ar);bs=set(bv);as_=set(av)
    retained=sorted(bs&as_);gained=sorted(as_-bs);lost=sorted(bs-as_)
    if any(not same_part(bv[i],av[i]) for i in retained):fail("retained_part_mismatch")
    bt=totals(bv,bs);at=totals(av,as_)
    if bt!=br["verified_subset"]["totals"] or at!=ar["verified_subset"]["totals"]:fail("subset_totals_mismatch")
    g=totals(av,gained);l=totals(bv,lost);r=totals(bv,retained)
    delta={k:g[k]-l[k] for k in FIELDS}
    if any(bt[k]!=r[k]+l[k] or at[k]!=r[k]+g[k] or at[k]-bt[k]!=delta[k] for k in FIELDS):fail("conservation_mismatch")
    transitions=[{"ordinal":i,"before":status(br,i),"after":status(ar,i)} for i in range(1,len(m["parts"])+1)]
    change=("mixed_change" if lost and gained else "regressed" if lost else "coverage_increased_without_loss" if gained else "unchanged")
    strict={"ran":False,"verified":False,"reason":"after_not_all_expected_unique_verified_no_extras",
            "declared_ordinals":[],"declared_order_quality_totals":None}
    if ar["status"]=="all_expected_valid_preview" and not ar["extra_ordinals"] and ar["all_expected_parts_valid"]:
        expected=list(range(1,len(m["parts"])+1));by={i:raw for i,raw in after}
        if sorted(by)!=expected or len(after)!=len(expected):fail("after_part_identity")
        # Temporary, bounded validation envelope for the complete supplied
        # independent parts in declared ordinal order; never emit/materialize bytes
        # or assert recovered original ordering/stream authenticity.
        am={"schema":"AQ03-V3-parts-1","header":m["header"],"numeric":m["numeric"],"chunk_rows":m["chunk_rows"],
            "parts":[{"ordinal":p["ordinal"],"bytes":p["bytes"],"sha256":p["raw_sha256"]} for p in m["parts"]]}
        wire=line(am)+b"".join(frame(i,by[i]) for i in expected)
        check=a.verify(io.BytesIO(wire))
        if not check["complete"] or check["joined"]!=at or len(check["parts"])!=len(expected):fail("strict_A_mismatch")
        for i,p in zip(expected,check["parts"]):
            if not p["accepted"] or not same_part(p,av[i]):fail("strict_A_part_mismatch")
        strict={"ran":True,"verified":True,"reason":None,"declared_ordinals":expected,
          "declared_order_quality_totals":check["joined"],"temporary_validation_envelope_sha256":sha(wire),
          "strict_A_receipt_sha256":sha(compact(check)),"scope":"Declared-order validation of exactly supplied complete parts only; not recovery or authenticity of original stream."}
    return {"schema":"AQ03-V3-C-gap-closure-receipt-1","status":"comparison_complete","source_commit":PARENT,
       "source_pins":PINS,"manifest_sha256":pin,"before_snapshot_canonical_sha256":sha(compact(req["before"])),
       "after_snapshot_canonical_sha256":sha(compact(req["after"])),"before_preview_sha256":bh,"after_preview_sha256":ah,
       "before_preview":br,"after_preview":ar,"producer_calls":{"B_preview":2,"A_strict":1 if strict["ran"] else 0},
       "retained_verified":retained,"gained_verified":gained,"lost_verified":lost,
       "missing_to_verified":[i for i in gained if i in br["missing_ordinals"]],
       "quarantine_to_verified":[i for i in gained if i in br["quarantined_ordinals"]],
       "transitions":transitions,"coverage_change":change,
       "conservation":{"verified_retained":r,"verified_gained":g,"verified_lost":l,"before":bt,"after":at,"delta":delta,"exact":True},
       "strict_ordered_verification":strict,"original_stream_reconstructed":False,"original_stream_verified":False,"whole_original_stream_aggregate":None,
       "scope":"Two caller-supplied snapshots only, no recovery of missing real data, no unchecked resume or authenticity claim."}
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:fail("input_limit")
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:fail("nonfinite"))
        o=audit(req);code=0
    except Refusal as e:
        o={"error":e.c}
        if e.detail is not None:o["detail"]=e.detail
        code=2
    except (OSError,ValueError,TypeError,UnicodeError,OverflowError,KeyError,RecursionError):
        o={"error":"invalid_request"};code=2
    sys.stdout.buffer.write(compact(o)+b"\n");return code
if __name__=="__main__":sys.exit(main())
