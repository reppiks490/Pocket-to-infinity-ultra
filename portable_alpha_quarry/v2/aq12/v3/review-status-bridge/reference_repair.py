"""AQ12-V2 opt-in repair of explicitly mapped missing internal references."""
import argparse,copy,hashlib,json,pathlib,sys
MAX_BYTES=524288
MAX_MANUAL=262144
PINS={"manual_pinned.py":("043f03924c02fa280b9fcdc6560924974e931afba703f305cb19ebb8570b7b53",5836),
      "migration_pinned.py":("3b01046fd134a7321249cc0d5dec7248fd4e0728f460f306f5d2b3ddcb13a0dd",2874)}
def require(ok):
    if not ok:raise ValueError("invalid_request")
def unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out);out[k]=v
    return out
def constant(_):raise ValueError("invalid_request")
def load_pin(name):
    path=pathlib.Path(__file__).with_name(name)
    digest,size=PINS[name]
    with path.open("rb") as f:data=f.read(size+1)
    require(len(data)==size and hashlib.sha256(data).hexdigest()==digest)
    ns={"__name__":"reviewed_pin","__file__":str(path)}
    exec(compile(data,name,"exec"),ns)
    return ns
def repair(req):
    require(isinstance(req,dict) and set(req)=={"apply","old","new","mappings"} and req["apply"] is True)
    for key in ("old","new"):
        require(len(json.dumps(req[key],ensure_ascii=True,separators=(",",":"),allow_nan=False).encode())<=MAX_MANUAL)
    compile_manual=load_pin("manual_pinned.py")["compile_manual"]
    migrate=load_pin("migration_pinned.py")["migrate"]
    # Both exact audited implementations are data-only with strict schema validation.
    ledger=migrate({k:req[k] for k in ("old","new","mappings")})
    before=compile_manual(req["new"])
    current_ids={x["id"] for x in before["outline"]}
    redirects=ledger["redirect_index"]
    new=copy.deepcopy(req["new"])
    by_id={s["id"]:s for s in new["sections"]}
    changed=[];used=set()
    expected=[]
    for ref in before["reference_audit"]:
        sid,index,target=ref["source"],ref["block_index"],ref["target"]
        key="#s-"+target
        row=ref.copy()
        if ref["status"]=="broken" and key in redirects:
            fragment=redirects[key]
            require(fragment.startswith("#s-") and fragment[3:] in current_ids and target not in current_ids)
            dest=fragment[3:]
            block=by_id[sid]["blocks"][index]
            require(block["type"]=="reference" and block["target"]==target)
            block["target"]=dest;used.add(key)
            changed.append({"source":sid,"block_index":index,"from":target,"to":dest})
            row["target"]=dest;row["status"]="resolved"
        expected.append(row)
    after=compile_manual(new)
    require(len(json.dumps(new,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode())<=MAX_MANUAL)
    require(after["outline"]==before["outline"] and after["toc"]==before["toc"] and after["reference_audit"]==expected)
    require(after["counts"]["broken"]==before["counts"]["broken"]-len(changed)
        and after["counts"]["resolved"]==before["counts"]["resolved"]+len(changed))
    return {"manual":new,"repaired":changed,"remaining_broken":[r for r in after["reference_audit"] if r["status"]=="broken"],
            "before_counts":before["counts"],"after_counts":after["counts"],
            "unused_mapping_sources":[k[3:] for k in sorted(set(redirects)-used)],
            "redirect_index_applied_to_reference_data_only":True,"active_redirect_created":False}
def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1);require(len(raw)<=MAX_BYTES)
        req=json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=constant)
        result=repair(req)
        print(json.dumps(result,ensure_ascii=True,sort_keys=True,allow_nan=False))
        return 0
    except (OSError,ValueError,TypeError,OverflowError,RecursionError):
        print('{"error":"invalid_request"}',file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
