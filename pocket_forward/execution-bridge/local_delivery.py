"""Consistent local task entry point for browser, desktop loopback and the portable CLI."""
import base64
import hashlib
import math
import re
from pocket_executor import canonical, digest, MAX_INPUT
from security_boundary import parse_frame
from local_office import OFFICE, MAX_PACKAGE, package


def _fail(hint):
    return {"status":"REFUSED","attempted":False,"next_action":hint,"missing_inputs":[],
            "recovery":[hint],"artifact":{},"steps":[]}


def _take_number(text):
    if not re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?",text,re.I):
        raise ValueError("Use comma or space separated numbers.")
    number=float(text)
    if not math.isfinite(number) or abs(number)>1e12:
        raise ValueError("Supply finite numbers up to 1e12.")
    return number


def inputs_from_text(goal, text, kind):
    """Decode a selected local document using explicit formats. Never infer file paths."""
    if not isinstance(text,str) or len(text.encode())>MAX_INPUT or not isinstance(kind,str):
        raise ValueError()
    if kind in OFFICE:
        return {"office":package(kind,text)}
    if kind=="png":
        if len(text)>4*((22*1024+2)//3) or len(base64.b64decode(text,validate=True))>22*1024:
            raise ValueError()
        return {"png":text}
    if kind=="project":
        return {"project_csv":text}
    if kind in ("gpx","ics","cashbook","srt","md"):
        return {kind:text}
    if kind=="json":
        value=parse_frame(text.encode() or b"{}")
        if type(value) is not dict:
            raise ValueError()
        return value
    if not text.strip():
        return {}
    if kind=="numbers":
        values=re.split(r"[\s,;]+",text.strip())
        return {"values":[_take_number(t) for t in values]}
    if kind=="csv":
        return {"csv":text}
    if kind=="python":
        return {"code":text}
    if kind=="outline":
        lines=[s.strip() for s in text.splitlines() if s.strip()]
        if len(lines)<2:
            raise ValueError()
        title=lines.pop(0).lstrip("# ").strip()
        slides=[]
        for line in lines:
            if line.startswith(("- ","* ","• ")):
                if not slides:
                    raise ValueError()
                slides[-1].append(line[2:].strip())
            else:
                slides.append([line.lstrip("# ").strip()])
        if not title or any(len(s)<2 for s in slides):
            raise ValueError()
        return {"title":title,"slides":slides}
    if kind=="note":
        first,sep,body=text.strip().partition("\n")
        if not sep or not body.strip():
            raise ValueError()
        return {"title":first.strip(),"text":body.strip()}
    if kind=="passages":
        return {"documents":[s.strip() for s in re.split(r"\n\s*\n",text) if s.strip()]}
    if kind=="text":
        return {"text":text}
    raise ValueError()


def deliver(plan, results):
    """Provide the validated terminal result once. Public and MCP task budgets are unchanged."""
    out=plan.out
    if (out["status"]!="TASK_EXECUTED" or not plan.steps or out["contradictions"] or out["recovery"]
        or any(s["kind"]!="local_compute" for s in out["steps"])):
        return
    last=plan.steps[-1]["id"]
    final=results[last]
    receipt=next(s for s in out["receipts"] if s["id"]==last)
    if not receipt.get("hash_verified") or receipt["result_sha256"]!=digest(final):
        raise ValueError()
    art=out["artifact"]
    if "bundle" in out:
        from local_packs import deliver_pack
        art["file"]=deliver_pack(out,results)
    elif isinstance(final,dict) and isinstance(final.get("file"),dict) and "base64" in final["file"]:
        f=final["file"]
        raw=base64.b64decode(f["base64"],validate=True)
        pin=hashlib.sha256(raw).hexdigest()
        if len(raw)!=final.get("bytes",len(raw)) or pin!=final.get("sha256",pin):
            raise ValueError()
        art["file"]={"file":f,"bytes":len(raw),"sha256":pin}
    elif "html" in art:
        raw=art["html"].encode()
        if hashlib.sha256(raw).hexdigest()!=art["html_sha256"]:
            raise ValueError()
        art["file"]={"file":{"name":"Pocket-app.html","mime":"text/html","base64":base64.b64encode(raw).decode()},
                     "bytes":len(raw),"sha256":art["html_sha256"]}
        art.pop("html")
    else:
        art["value"]=final
        art["value_sha256"]=digest(final)
    if len(canonical(out))>224*1024:
        art.pop("value",None)
        art.pop("value_sha256",None)
        art.pop("file",None)
        raise ValueError()


def run_local_task(executor, message, *, capture_flow=None):
    """No provider permission or caller-supplied approval fields pass this boundary."""
    from task_intelligence import run_task
    try:
        if isinstance(message,dict) and "collection" in message:
            from local_collection import collect
            return collect(executor,message,capture_flow)
        if not isinstance(message,dict) or set(message)-{"goal","inputs","text","format","mode","review","sheet","start"}:
            raise ValueError()
        mode=message.get("mode","plan")
        goal=message.get("goal")
        if not isinstance(goal,str) or mode not in ("execute","plan"):
            raise ValueError()
        provenance=None
        if {"text","format"} & message.keys():
            if "inputs" in message or {"text","format"}-message.keys():
                raise ValueError()
            try:
                kind=message["format"]
                body=message["text"]
                if (kind in ("docx","xlsx","pptx") and type(body) is str
                        and len(body)>MAX_PACKAGE*4//3):
                    from compact_office import compact, MAX_SOURCE
                    if len(body)>4*((MAX_SOURCE+2)//3):
                        raise ValueError()
                    raw=base64.b64decode(body,validate=True)
                    if base64.b64encode(raw).decode()!=body:
                        raise ValueError()
                    if len(raw)>MAX_PACKAGE:
                        provenance=compact(kind,raw)
                        body=provenance.pop("data")
                supplied=inputs_from_text(goal,body,kind)
            except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):
                if message.get("format") in OFFICE:
                    return _fail("Use a small, unencrypted Office file. Plain XLSX, DOCX and PPTX templates can be up to 45 KiB if their checked content fits 23 KiB. ODS and ODT must fit 23 KiB.")
                if message.get("format")=="png":
                    return _fail("Choose a non-interlaced PNG image up to 22 KiB.")
                return _fail("Check the selected input format, use UTF-8 and keep inputs below 32 KiB.")
        else:
            supplied=message.get("inputs",{})
        if "start" in message:
            if message.get("format") not in ("project","csv"):
                return _fail("Set a start date only for project CSV imports.")
            supplied["start"]=message["start"]
        if "sheet" in message:
            if message.get("format") not in ("ods","xlsx") or type(message["sheet"]) is not str or len(message["sheet"])>128:
                return _fail("Set a sheet name only for XLSX or ODS files.")
            supplied["sheet"]=message["sheet"]
        # Normalize the single, closed privacy-preserving export instruction.
        # Leave every broader negative or consequential instruction to the existing refusals.
        if set(supplied)=={"ics"} and re.fullmatch(
                r"(?:export|save|create) (?:my )?availability without (?:meeting |event )?(?:titles|names|details)[.!]?",
                goal.strip(),re.I):
            goal="Export freebusy"
        request={"goal":goal,"inputs":supplied,"execute_authorized":mode=="execute",
                 "permissions":{"allow_public_reads":False}}
        if "review" in message:
            if provenance:
                prior=run_task(executor,{**request,"execute_authorized":False},"plan",local_delivery=True)
                pin=prior.get("review_sha256",prior.get("workflow_sha256"))
                if (prior.get("status")!="TASK_PLANNED" or not pin or
                        message["review"]!=digest({"plan":pin,"source":provenance["source_sha256"]})):
                    return _fail("This file or workflow differs from the reviewed request. Review again.")
                request["reviewed_workflow_sha256"]=pin
            else:
                request["reviewed_workflow_sha256"]=message["review"]
        result=run_task(executor,request,mode,local_delivery=True,capture_flow=capture_flow)
        if provenance:
            result["import_receipt"]=provenance
            if result.get("workflow_sha256"):
                result["review_sha256"]=digest({"plan":result.get("review_sha256",result["workflow_sha256"]),"source":provenance["source_sha256"]})
            result["findings"]=provenance["notices"]+result.get("findings",[])
        return result
    except (TypeError,ValueError,RecursionError,OverflowError):
        return _fail("Use a local task goal and a single input format.")
