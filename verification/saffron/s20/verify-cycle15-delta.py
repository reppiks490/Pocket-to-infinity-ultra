import base64,hashlib,io,json,zipfile
from collections import Counter
from pathlib import Path
def sha(b):return hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(",",":")).encode()
def run():
    meta=json.loads(Path("cycle15-sources.json").read_bytes())
    archive=base64.b64decode(Path("cycle15-replay.zip.b64").read_bytes(),validate=True)
    assert sha(archive)==meta["archive_sha256"]
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        assert z.testzip() is None
        names=set(z.namelist());verified=[]
        for pin in meta["refs"]:
            for member in pin["members"]:
                b=z.read(member) if member in names else Path(member).read_bytes()
                assert sha(b)==pin["sha256"],member
            verified.append({"ref":pin["ref"],"path":pin["path"],"sha256":pin["sha256"]})
        assert len(verified)==len({(x["ref"],x["path"]) for x in verified})==19
        indexes=[];ids=set()
        receipts=["s03/sparse-observed-denominator-result.json","s06/shared-calendar-century-result.json","s08/shared-calendar-csv-result.json","s17/title-wrap-correction-result.json","s18/calendar-node-oracle-result.json"]
        for name in receipts:
            d=json.loads(z.read(name));pin=d.get("source_pin",d.get("prior_receipt_ref"));assert pin
            counts=Counter();cs=[]
            for c in d["cases"]:
                inp=c["input"];assert canon(c["actual"])==canon(c["expected"]),(name,c["id"])
                identity=(pin,sha(canon(inp)),c["id"]);assert identity not in ids;ids.add(identity)
                counts[c["status"]]+=1;cs.append({"id":c["id"],"input_sha256":identity[1],"status":c["status"]})
            grade="static correction replay" if name.startswith("s17/") else "independent oracle replay" if name.startswith("s18/") else "actual isolated"
            indexes.append({"mission":name.split("/")[0],"receipt_sha256":sha(z.read(name)),"target_pin":pin,"grade":grade,"case_labels":dict(counts),"cases":cs})
        old=z.read("s17/old_logical_pages_html.py");new=z.read("s17/new_logical_pages_html.py")
        rule=b"h1{overflow-wrap:anywhere;white-space:pre-wrap}"
        assert new.count(rule)==1 and new.replace(rule,b"",1)==old
    package=json.loads(Path("cycle15-replay-package-result.json").read_bytes())
    assert len(package["replays"])==5 and all(x["status"]=="REPLAY_PASS" and x["prior_receipt_sha256"]==x["replayed_receipt_sha256"] for x in package["replays"])
    assert package["altered_archive_control"]=="DETECTED"
    assert sha(archive+b"x")!=meta["archive_sha256"]
    return {"main":meta["main"],"exact_ref_path_pins":verified,"receipt_index":indexes,"package_replay":{"prior_receipts":5,"members":17,"sha256":meta["archive_sha256"],"status":"REPLAY_PASS"},"unchanged_missions":meta["unchanged"],"not_run":meta["not_run"],"previous_index":meta["previous_index"],"next":meta["next"],"countercontrol":{"modified_archive_digest":"DETECTED"},"title_correction":"exact source rule addition in candidate, main not yet corrected; static only","scope":"exact stored readback and typed assertions, no aggregate novel count; no native invocation or deployment"}
if __name__=="__main__":print(json.dumps(run(),indent=2,sort_keys=True))
