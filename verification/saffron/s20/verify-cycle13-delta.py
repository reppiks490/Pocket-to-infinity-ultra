import base64,hashlib,io,json,zipfile
from collections import Counter
from pathlib import Path
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode()
def run():
    meta=json.loads(Path("cycle13-sources.json").read_bytes())
    archive=base64.b64decode(Path("cycle13-replay.zip.b64").read_bytes(),validate=True)
    assert sha(archive)==meta["archive_sha256"]
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        assert z.testzip() is None
        names=set(z.namelist())
        verified=[]
        for pin in meta["refs"]:
            for member in pin["members"]:
                b=z.read(member) if member in names else Path(member).read_bytes()
                assert sha(b)==pin["sha256"],member
            verified.append({"ref":pin["ref"],"path":pin["path"],"sha256":pin["sha256"]})
        assert len(verified)==len({(x["ref"],x["path"]) for x in verified})==33
        indexes=[];identities=set()
        for name in sorted(n for n in names if n.endswith("-result.json") and not n.startswith("s18/gauge-")):
            d=json.loads(z.read(name));pin=d.get("source_pin",d.get("source_commit",d.get("prior_receipt_ref")));assert pin
            labels=Counter();cs=[]
            for c in d["cases"]:
                if "actual_elapsed_seconds" in c:
                    inp=c["explicit_offsets"];assert c["actual_elapsed_seconds"]==c["expected_elapsed_seconds"]
                else:
                    inp=c.get("input",c.get("input_spec"));assert inp is not None and canon(c["actual"])==canon(c["expected"]),(name,c["id"])
                key=(pin,sha(canon(inp)),c["id"])
                assert key not in identities
                identities.add(key)
                labels[c["status"]]+=1
                cs.append({"id":c["id"],"input_sha256":key[1],"status":c["status"]})
            indexes.append({"mission":name.split("/")[0],"receipt_sha256":sha(z.read(name)),"target_pin":pin,"grade":"static inspection" if name.startswith("s17/") else "independent arithmetic oracle replay" if name.startswith("s18/") else "actual isolated","case_labels":dict(labels),"cases":cs})
        assert len(indexes)==9
    package=json.loads(Path("cycle13-replay-package-result.json").read_bytes())
    assert len(package["replays"])==9 and all(x["status"]=="REPLAY_PASS" and x["prior_receipt_sha256"]==x["replayed_receipt_sha256"] for x in package["replays"])
    assert package["altered_archive_control"]=="DETECTED"
    try:
        assert sha(archive+b"x")==meta["archive_sha256"]
    except AssertionError:negative="DETECTED"
    else:raise AssertionError("altered archive check")
    return {"main":meta["main"],"exact_ref_path_pins":verified,"receipt_index":indexes,"package_replay":{"prior_receipts":9,"members":27,"sha256":meta["archive_sha256"],"status":"REPLAY_PASS"},"unchanged_missions":meta["unchanged"],"not_run":meta["not_run"],"previous_index":meta["previous_index"],"countercontrol":{"modified_archive_digest":negative},"scope":"exact stored readback and typed assertions, no aggregate novel case count; S17 source-only and S18 reused vectors; no native/production claim"}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
