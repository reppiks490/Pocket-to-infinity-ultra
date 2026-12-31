"""Read-only independent CSV part recovery preview; never whole-stream custody."""
import hashlib,json,pathlib,sys,types,collections

PINS={"pinned_split_custody.py":"a2c5df1a22594ebb0f3e211d0b501093fcc56185bc2a2538ae20ce82f616b0d5",
      "pinned_csvqa.py":"2201696447b9d0ebb255f3c72ca5aaf0168bb1c7906937836d389c01d8689e14"}
SOURCE_COMMIT="235473a5458e5960445a6009bc150f129d7c8d2d"
MAX_FRAMES=256
def compact(obj):return json.dumps(obj,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode("ascii")
def sha(b):return hashlib.sha256(b).hexdigest()
def fixed():
    base=pathlib.Path(__file__).resolve().parent;raws={}
    for name,digest in PINS.items():
        p=base/name
        with p.open("rb") as f:b=f.read(32769)
        if len(b)>32768 or sha(b)!=digest:raise ValueError("dependency_pin")
        raws[name]=b
    m=types.ModuleType("reviewed_AQ03_v3")
    m.__file__=str(base/"pinned_split_custody.py")
    exec(compile(raws["pinned_split_custody.py"],"<pinned-aq03-v3>","exec"),m.__dict__)
    # Underlying scanner is itself byte-pin checked by the unchanged library.
    return m,m.scanner()
def manifest(raw,old):
    envelope=old.json_line(raw,old.MAX_HEADER_BYTES)
    if not old.keys(envelope,("schema","manifest_sha256","manifest")) or envelope["schema"]!="AQ03-V3-recovery-preview-1":
        raise old.Invalid("manifest_invalid")
    m=envelope["manifest"];pin=envelope["manifest_sha256"]
    if (not old.keys(m,("schema","header","numeric","chunk_rows","parts"))
        or m["schema"]!="AQ03-V3-recovery-manifest-1" or type(pin) is not str or old.SHA.fullmatch(pin) is None
        or type(m["parts"]) is not list or not 1<=len(m["parts"])<=old.MAX_PARTS):
        raise old.Invalid("manifest_invalid")
    mapped=[]
    for part in m["parts"]:
        if not old.keys(part,("ordinal","bytes","raw_sha256","logical_chunks_sha256")) or type(part["logical_chunks_sha256"]) is not str or old.SHA.fullmatch(part["logical_chunks_sha256"]) is None:
            raise old.Invalid("manifest_invalid")
        mapped.append({"ordinal":part["ordinal"],"bytes":part["bytes"],"sha256":part["raw_sha256"]})
    # Reuse fixed original manifest bounds, ordinal, header/numeric policy.
    old.manifest(compact({"schema":"AQ03-V3-parts-1","header":m["header"],"numeric":m["numeric"],"chunk_rows":m["chunk_rows"],"parts":mapped})+b"\n")
    if sha(compact(m))!=pin:raise old.Invalid("manifest_pin_mismatch")
    return m,pin
def preview(stream):
    result={"schema":"AQ03-V3-recovery-preview-receipt-1","status":"refused","reason":None,
      "source_commit":SOURCE_COMMIT,"source_pins":PINS,"manifest_sha256":None,"manifest_anchor_matched":False,
      "whole_stream_verified":False,"whole_stream_aggregate":None,"joined":None,"verified_subset":None,
      "all_expected_parts_valid":False,"all_supplied_frames_complete":False,
      "valid_ordinals":None,"missing_ordinals":None,"quarantined_ordinals":None,"extra_ordinals":None,"frames":[]}
    def refuse(reason):
        result["reason"]=reason;return result
    try:old,scanner=fixed()
    except (ValueError,OSError):return refuse("dependency_pin")
    try:m,pin=manifest(stream.readline(old.MAX_HEADER_BYTES+1),old)
    except old.Invalid as e:
        return refuse("manifest_pin_mismatch" if str(e)=="manifest_pin_mismatch" else "manifest_invalid")
    except (ValueError,TypeError,RecursionError,OSError):return refuse("manifest_invalid")
    result.update(manifest_sha256=pin,manifest_anchor_matched=True)
    by_ordinal={p["ordinal"]:p for p in m["parts"]}
    want_header=sha(json.dumps(m["header"],ensure_ascii=True,separators=(",",":")).encode())
    counts=collections.Counter();declared_total=0;all_complete=True
    try:
        while True:
            raw=stream.readline(old.MAX_FRAME_BYTES+1)
            if not raw:break
            if len(result["frames"])>=MAX_FRAMES:return refuse("frame_count_limit")
            try:f=old.json_line(raw,old.MAX_FRAME_BYTES)
            except old.Invalid:return refuse("frame_invalid")
            if not old.keys(f,("ordinal","bytes")) or not old.integer(f["ordinal"],1,2147483647) or not old.integer(f["bytes"],1,old.MAX_PART_BYTES):
                return refuse("frame_invalid")
            declared_total+=f["bytes"]
            if declared_total>old.MAX_TOTAL_BYTES:return refuse("supplied_byte_limit")
            ordinal=f["ordinal"];spec=by_ordinal.get(ordinal);counts[ordinal]+=1
            frame=old.Frame(stream,f["bytes"]);logical=hashlib.sha256();summary=None;rc=None
            if spec is not None and spec["bytes"]==f["bytes"]:
                def emit(rec):
                    nonlocal summary
                    if rec["type"]=="chunk":logical.update(compact(rec)+b"\n")
                    else:summary=rec
                rc=scanner.audit(frame,m["numeric"],m["chunk_rows"],emit)
            # Bounded to frame, never read past declared length.
            frame.drain()
            all_complete=all_complete and frame.remaining==0
            raw_sha=frame.sha.hexdigest();logical_sha=logical.hexdigest() if summary is not None else None
            if frame.remaining:reason="truncated_part"
            elif spec is None:reason="unexpected_ordinal"
            elif spec["bytes"]!=f["bytes"]:reason="length_mismatch"
            elif raw_sha!=spec["raw_sha256"]:reason="raw_digest_mismatch"
            elif rc or not summary or not summary["complete"]:reason="logical_incomplete"
            elif summary["header_sha256"]!=want_header:reason="header_mismatch"
            elif summary["bytes_read"]!=frame.count:reason="logical_byte_mismatch"
            elif logical_sha!=spec["logical_chunks_sha256"]:reason="logical_digest_mismatch"
            else:reason=None
            result["frames"].append({"arrival_index":len(result["frames"]),"ordinal":ordinal,
              "declared_bytes":f["bytes"],"raw_bytes":frame.count,"raw_sha256":raw_sha,
              "raw_complete":frame.remaining==0,"logical_chunks_sha256":logical_sha,
              "individual_reason":reason,"reason":reason,"logical":summary,
              "disposition":"pending_preview"})
            if frame.remaining:break
    except OSError:return refuse("io_error")
    # Entire bounded finite supplied frame scan observed. Absence of an ordinal
    # is merely absence from this supplied set, not permanent loss.
    valid=[];quarantined=set();extras=set()
    totals={k:0 for k in old.FIELDS};totals.update(parts=0,bytes=0)
    for f in result["frames"]:
        i=f["ordinal"]
        if i not in by_ordinal:
            f["disposition"]="unexpected_extra";extras.add(i)
        elif counts[i]!=1:
            f["disposition"]="quarantined_duplicate";f["reason"]="duplicate_ordinal";quarantined.add(i)
        elif f["individual_reason"] is not None:
            f["disposition"]="quarantined";quarantined.add(i)
        else:
            f["disposition"]="verified";valid.append(i)
            for k in old.FIELDS:totals[k]+=f["logical"][k]
            totals["parts"]+=1;totals["bytes"]+=f["raw_bytes"]
    missing=sorted(set(by_ordinal)-set(counts));valid.sort()
    assert set(valid).isdisjoint(quarantined) and len(valid)+len(missing)+len(quarantined)==len(by_ordinal)
    all_expected=len(valid)==len(by_ordinal)
    result.update(status="all_expected_valid_preview" if all_expected and not extras else "incomplete_preview",
        all_expected_parts_valid=all_expected,all_supplied_frames_complete=all_complete,
        valid_ordinals=valid,missing_ordinals=missing,quarantined_ordinals=sorted(quarantined),extra_ordinals=sorted(extras),
        verified_subset={"scope":"exact individually verified unique expected ordinals only; not whole stream",
                        "ordinals":valid,"totals":totals})
    return result
def main():
    r=preview(sys.stdin.buffer)
    sys.stdout.buffer.write(compact(r)+b"\n")
    return 0 if r["status"]=="all_expected_valid_preview" else 2
if __name__=="__main__":sys.exit(main())
