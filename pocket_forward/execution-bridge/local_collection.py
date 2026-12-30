"""Review, execute and assemble a bounded set of independent local file jobs."""
import base64
from hashlib import sha256
import html
import io
import json
import re
import zipfile
from lab_capsules import seal, zip_bytes
from local_exports import export, FILE_SCHEMA
from pocket_executor import canonical, digest, Refused

SCHEMA={"type":"object","required":["items"],"additionalProperties":False,
        "description":"Collect up to six local exports in one indexed ZIP. Plan first. Keep total JSON below 60 KiB.",
        "properties":{"items":{"type":"array","minItems":1,"maxItems":6,
            "items":{**FILE_SCHEMA,"properties":{k:v for k,v in FILE_SCHEMA["properties"].items() if k!="review"}}},
            "review":FILE_SCHEMA["properties"]["review"]}}
LIMIT=135*1024

def require(ok):
    if not ok:
        raise Refused("File proof mismatch")


def sha(b):
    return sha256(b).hexdigest()


def index_html(jobs,pin):
    title="Pocket collection"
    page="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>Pocket collection</title>
<style>
body{font:16px/1.5 system-ui;background:#10182b;color:#f1f6ff;max-width:1040px;margin:auto;padding:6vw}
h1{font-size:clamp(34px,6vw,63px);letter-spacing:-.05em;margin:0}
h2{font-size:21px;margin:7px 0 12px}small,p{color:#acc2da}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr));gap:16px;margin:28px 0}
section{background:#1b2944;padding:22px;border:1px solid #385070;border-radius:16px}
a{color:#86e7da;text-decoration:none}section a{display:flex;justify-content:space-between;gap:8px;border-top:1px solid #344664;padding:10px 0}
a:hover,a:focus{text-decoration:underline}code{overflow-wrap:anywhere;color:#b3c7dd}
</style><header>POCKET / LOCAL EXPORT</header>"""
    page+='<h1>'+title+'</h1><p>Extract the entire ZIP before opening files. The links below use the adjacent folders.</p><main>'
    for j in jobs:
        page+='<section><small>'+html.escape(j["folder"].upper())+' · '+str(len(j["steps"]))+' verified steps</small>'
        page+='<h2>'+html.escape(j["output"].replace('_zip','').replace('_',' ').title())+'</h2>'
        for item in j["files"]:
            name=html.escape(item["name"])
            page+='<a href="'+j["folder"]+'/'+name+'">'+name+'<small>'+format(item["bytes"],",")+' B</small></a>'
        page+='</section>'
    page+='</main><a href="collection.json">Execution record</a> · <a href="SHA256SUMS.txt">Checksums</a>'
    return (page+'<p>Review SHA-256<br><code>'+pin+'</code></p></html>').encode()


def documents(result, job):
    art=result["artifact"]["file"]
    raw=base64.b64decode(art["file"]["base64"],validate=True)
    require(0<len(raw)==art["bytes"]<=LIMIT and sha(raw)==art["sha256"])
    if "bundle" not in result:
        name=art["file"]["name"]
        require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}",name) and not job["output"].endswith("_zip"))
        return {name:raw},[dict(name=name,bytes=len(raw),sha256=sha(raw))]
    # Only unpack the in-memory results of Pocket's own live pack writer.
    # User-supplied ZIPs are never opened at this boundary.
    require(job["output"].endswith("_zip") and job["outputs"]==result["bundle"]["outputs"])
    expected=set(job["outputs"].values())|{"manifest.json","SHA256SUMS.txt"}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(len(z.infolist())==len(expected) and set(z.namelist())==expected
                and sum(i.file_size for i in z.infolist())<=1024*1024)
        files={name:z.read(name) for name in expected}
    require(seal({k:v for k,v in files.items() if k!="SHA256SUMS.txt"})==files)
    manifest=json.loads(files["manifest.json"])
    require(manifest["schema"]=="pocket.delivery/1" and manifest["steps"]==job["steps"]
            and manifest["workflow_sha256"]==job["workflow_sha256"] and
            manifest["review_sha256"]==job["plan_sha256"])
    inventory=[]
    require(len(manifest["files"])==len(job["outputs"]))
    for step,name in job["outputs"].items():
        item=dict(name=name,bytes=len(files[name]),sha256=sha(files[name]))
        require(dict(item,step=step) in manifest["files"])
        inventory.append(item)
    return files,inventory


def collect(engine,message,capture=None):
    """One finite local batch. Planning performs no dispatch. A failure withholds the whole ZIP."""
    jobs=[]; unique=[]; index={}; repeated=[]
    out=dict(status="TASK_BLOCKED",attempted=False,artifact={},jobs=jobs,duplicates=repeated)
    def fail(why):
        if out["attempted"]:out["status"]="TASK_PARTIAL"
        out.update(artifact={},next_action=why,recovery=[why])
        return out
    current=0
    try:
        spec=message.get("collection")
        mode=message.get("mode","plan")
        if (set(message)-{"collection","mode"} or mode not in ("plan","execute")
            or type(spec) is not dict or set(spec)-{"items","review"}
            or mode=="plan" and "review" in spec or type(spec.get("items")) is not list
            or not 1<=len(spec["items"])<=6 or len(canonical(spec))>60*1024):
            return fail("Choose one to six file jobs with up to 60 KiB of JSON in total.")
        for current,req in enumerate(spec["items"],1):
            if type(req) is not dict or "review" in req:
                return fail("Use one review for the collection. Check item "+str(current)+".")
            key=digest(req)
            if key in index:
                repeated.append(dict(item=current,same_as=index[key]))
                continue
            plan=export(engine,req,"plan",None)
            if plan["status"]!="TASK_PLANNED" or not plan.get("steps"):
                return fail("Item "+str(current)+". "+plan.get("next_action","Check this input."))
            require(not plan["attempted"] and all(s["kind"]=="local_compute" for s in plan["steps"]))
            # A compacted Office package binds the outer review to the original bytes.
            # The internal pack manifest binds the reduced workflow separately.
            review=plan["review_sha256"]
            inner=digest({"workflow":plan["workflow_sha256"],"bundle":plan["bundle"]}) if "bundle" in plan else plan["workflow_sha256"]
            jobs.append(dict(item=current,folder=f'{len(jobs)+1:02}-{req["format"]}',format=req["format"],
                       output=req["output"],request_sha256=key,review_sha256=review,plan_sha256=inner,
                       workflow_sha256=plan["workflow_sha256"],outputs=plan.get("bundle",{}).get("outputs",{}),
                       steps=[dict(id=s["id"],route=s["route"]) for s in plan["steps"]]))
            index[key]=current;unique.append(req)
        pin=digest({"schema":"pocket.collection/1","jobs":jobs,"duplicates":repeated})
        out["review_sha256"]=pin
        if mode=="plan":
            out.update(status="TASK_PLANNED",next_action="Review all file jobs, then repeat in execute mode with collection.review set to review_sha256.")
            return out
        if spec.get("review")!=pin:
            return fail("The complete collection needs a matching review. Plan again after editing any item.")
        payload={}
        for req,job in zip(unique,jobs):
            current=job["item"]
            out["attempted"]=True
            response=export(engine,dict(req,review=job["review_sha256"]),"execute",capture)
            if response["status"]!="TASK_EXECUTED":
                job["status"]=response["status"]
                clue=next(iter(response.get("recovery",[])),response.get("next_action","Use a smaller input."))
                return fail("Item "+str(current)+" failed. "+clue+" No collection was returned.")
            require(response["review_sha256"]==job["review_sha256"] and response["workflow_sha256"]==job["workflow_sha256"])
            receipts={r["id"]:r for r in response["receipts"]}
            require(len(receipts)==len(response["receipts"])==len(job["steps"]))
            for step in job["steps"]:
                r=receipts[step["id"]]
                require(r.get("hash_verified") and r["status"]=="EXECUTED" and step["route"]==r["route"])
                step.update(input_sha256=r["input_sha256"],result_sha256=r["result_sha256"])
            files,job["files"]=documents(response,job)
            payload.update({job["folder"]+"/"+k:v for k,v in files.items()})
            job["status"]="VERIFIED"
        payload["collection.json"]=canonical(dict(schema="pocket.collection/1",review_sha256=pin,jobs=jobs,duplicates=repeated))+b"\n"
        payload["index.html"]=index_html(jobs,pin)
        raw=zip_bytes(seal(payload))
        if len(raw)>LIMIT:
            return fail("The combined download exceeds 135 KiB. Choose fewer items or smaller files.")
        out.update(status="TASK_EXECUTED",next_action="Extract the complete ZIP and open index.html.",
                   artifact={"file":dict(bytes=len(raw),sha256=sha(raw),file=dict(name="Pocket-Collection.zip",
                             mime="application/zip",base64=base64.b64encode(raw).decode()))})
        if len(canonical(out))>224*1024:
            return fail("Use fewer jobs so the receipts and files fit in one response.")
        return out
    except (KeyError,ValueError,IndexError,TypeError,RecursionError,OverflowError,AttributeError,zipfile.BadZipFile):
        return fail(("File verification failed for item " if out["attempted"] else "Check the format, date or requested output of item ")+str(current)+".")
