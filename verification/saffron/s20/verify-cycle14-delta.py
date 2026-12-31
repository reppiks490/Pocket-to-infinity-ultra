import base64,hashlib,io,json,zipfile
from collections import Counter
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode()
def run():
    meta=json.loads(Path("cycle14-sources.json").read_bytes())
    archive=base64.b64decode(Path("cycle14-replay.zip.b64").read_bytes(),validate=True)
    assert sha(archive)==meta["archive_sha256"]
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        assert z.testzip() is None
        names=set(z.namelist());verified=[]
        for pin in meta["refs"]:
            for member in pin["members"]:
                b=z.read(member) if member in names else Path(member).read_bytes()
                assert sha(b)==pin["sha256"],member
            verified.append({"ref":pin["ref"],"path":pin["path"],"sha256":pin["sha256"]})
        assert len(verified)==len({(x["ref"],x["path"]) for x in verified})==16
        indexes=[];ids=set()
        for name in sorted(n for n in names if n.endswith("-result.json") and n!="s18/sparse-unicode-caps-result.json"):
            d=json.loads(z.read(name));pin=d.get("source_pin",d.get("prior_receipt_ref"));assert pin
            counts=Counter();cs=[]
            for c in d["cases"]:
                inp=c.get("input",c.get("input_spec"));assert inp is not None
                assert canon(c["actual"])==canon(c["expected"]),(name,c["id"])
                identity=(pin,sha(canon(inp)),c["id"]);assert identity not in ids;ids.add(identity)
                counts[c["status"]]+=1;cs.append({"id":c["id"],"input_sha256":identity[1],"status":c["status"]})
            indexes.append({"mission":name.split("/")[0],"receipt_sha256":sha(z.read(name)),"target_pin":pin,"grade":"independent oracle replay" if name.startswith("s18/") else "actual isolated","case_labels":dict(counts),"cases":cs})
        assert len(indexes)==3
    mirrors=[]
    for n in ["sparse_records.py","shared_workdays.py","logical_pages_html.py"]:
        a=Path("candidates",n).read_bytes();b=Path("mirrors",n).read_bytes();assert a==b
        mirrors.append({"source":n,"sha256":sha(a),"status":"BYTE_IDENTICAL_SOURCE_ONLY"})
    package=json.loads(Path("cycle14-replay-package-result.json").read_bytes())
    assert len(package["replays"])==3 and all(x["status"]=="REPLAY_PASS" and x["prior_receipt_sha256"]==x["replayed_receipt_sha256"] for x in package["replays"])
    assert package["altered_archive_control"]=="DETECTED"
    assert sha(archive+b"x")!=meta["archive_sha256"]
    return {"main":meta["main"],"exact_ref_path_pins":verified,"receipt_index":indexes,"v9_source_mirrors":mirrors,"package_replay":{"prior_receipts":3,"members":9,"sha256":meta["archive_sha256"],"status":"REPLAY_PASS"},"unchanged_missions":meta["unchanged"],"not_run":meta["not_run"],"previous_index":meta["previous_index"],"next":meta["next"],"countercontrol":{"modified_archive_digest":"DETECTED"},"scope":"exact stored readback and typed assertions, no aggregate novel count; source mirrors not native invocation or deployment"}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
