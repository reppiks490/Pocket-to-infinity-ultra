"""Bounded views of checked results for hosts with small context windows."""
import hashlib
import re
from ultra.common import encode, digest, parse, require, Refusal
from .flow import check, checked_path, pick, verify, TOTAL


def budget(value):
    require(type(value) is int and 1024 <= value <= 65536, "Choose a response budget from 1024 to 65536 bytes.")
    return value


def fit_response(body, limit):
    require(len(encode(body))<=budget(limit), "Increase the response budget.")
    return body


def read_cached(runner,request_id,result_sha256):
    """Load only completed records whose envelope and result both still match."""
    require(type(request_id) is str and re.fullmatch(r"[A-Za-z0-9_.-]{1,80}",request_id) and
            type(result_sha256) is str and re.fullmatch("[0-9a-f]{64}",result_sha256))
    item=runner.cache.get(request_id)
    require(item and item["done"] and hashlib.sha256(item["payload"]).hexdigest()==item["checksum"],
            "No matching completed result in this process.")
    body=parse(item["payload"],TOTAL)
    require(body["status"]=="EXECUTED" and body["request_id"]==request_id and
            body["plan_sha256"]==item["plan"] and
            digest(body["result"])==body["result_sha256"]==result_sha256,
            "No matching completed result in this process.")
    return body


def shape(value):
    if type(value) is dict:
        return {"type":"object","keys":len(value)}
    if type(value) is list:
        return {"type":"array","items":len(value)}
    if type(value) is str and len(value)>64:
        return {"type":"string","characters":len(value)}
    if type(value) is int and value.bit_length()>256:
        return {"type":"integer","digits":len(str(abs(value)))}
    return {"value":value}


def outline(value,limit):
    """A deterministic index with explicit omissions. Never paraphrase an input."""
    info=shape(value)
    if type(value) in (dict,list):
        count=len(value)
        rows=[]
        # Use actual encoded costs. Cap the number of examined children so a
        # million-cell payload cannot cause a second unbounded summary.
        keys=sorted(value)[:96] if type(value) is dict else range(min(count,96))
        for k in keys:
            if type(k) is str and len(k)>128:
                continue
            child=shape(value[k])
            row=dict(key=k,**child)
            if len(encode(row))>384:
                continue
            rows.append(row)
            if len(encode(rows))>limit-110:
                rows.pop()
                break
        info.update(children=rows,omitted=count-len(rows))
    return info


def concise(response,limit):
    """Return the full receipt when it fits, otherwise summarize without rerunning."""
    budget(limit)
    if len(encode(response))<=limit:
        return response
    status=response["status"]
    keep=("status","request_id","plan_sha256","result_sha256","failed_step","verified_prefix",
          "recovery","reused_steps","replayed")
    short={k:response[k] for k in keep if k in response}
    short.update(steps_completed=len(response["steps"]),checks_passed=sum(r["checks"] for r in response["steps"]))
    if status=="EXECUTED":
        result=response["result"]
        short["result_bytes"]=len(encode(result))
        short["next"]="Use pocket_result with request_id, result_sha256 and a path. No rerun is needed."
        available=limit-len(encode(short))-40
        if len(encode(result))<=available:
            short["result"]=result
        elif available>=256:
            short["outline"]=outline(result,available)
        if len(encode(short))>limit:
            short.pop("outline",None)
    return fit_response(short,limit)


def fragment(raw,offset,body,limit):
    """Return lossless UTF-8 slices of canonical JSON and byte-precise cursors."""
    require(type(offset) is int and 0<=offset<len(raw) and (raw[offset]&0xc0)!=0x80,
            "Use next_byte from the preceding page, starting at zero.")
    # Quoting a large number of quotes or backslashes can double the wire size.
    # Binary search code points rather than splitting a UTF-8 sequence.
    text=raw[offset:offset+limit].decode("utf8",errors="ignore")
    require(text)
    lo,hi=0,len(text)
    while lo<hi:
        n=(lo+hi+1)//2
        trial=dict(body,offset=offset,json_utf8=text[:n],next_byte=len(raw))
        if len(encode(trial))<=limit:
            lo=n
        else:
            hi=n-1
    require(lo>0,"Increase the page budget.")
    data=text[:lo]
    end=offset+len(data.encode("utf8"))
    return fit_response(dict(body,offset=offset,json_utf8=data,next_byte=end if end<len(raw) else None),limit)


def readback(runner,args):
    required={"request_id","result_sha256"}
    require(type(args) is dict and required<=args.keys()<=required|{"budget","mode","path","offset","checks"})
    mode=args.get("mode","view")
    require(mode in ("view","page","check","receipt"),"Unknown result operation.")
    limit=budget(args.get("budget",4096))
    path=args.get("path",[])
    checked_path(path)
    require(len(encode(path))<=limit//3,"Path too large for the chosen budget.")
    require(mode=="page" or "offset" not in args,"Offsets are for page mode.")
    require(("checks" in args)==(mode=="check"),"Use checks only in check mode.")
    record=read_cached(runner,args["request_id"],args["result_sha256"])
    base=dict(request_id=record["request_id"],result_sha256=record["result_sha256"])
    if mode=="receipt":
        require(not path)
        receipt={k:v for k,v in record.items() if k!="result"}
        return fit_response(receipt,limit)
    obj=pick(record["result"],path)
    raw=encode(obj)
    scope=dict(base,path=path,node_bytes=len(raw),node_sha256=hashlib.sha256(raw).hexdigest())
    if mode=="check":
        conditions=args["checks"]
        require(type(conditions) is list and 1<=len(conditions)<=12 and len(encode(conditions))<=65536,
                "Choose 1 to 12 bounded assertions.")
        failed=[]
        for i,c in enumerate(conditions):
            check(c)
            require("near" not in c,"Use equality, SHA-256 or a numeric range on a saved value.")
            try:
                verify(obj,[c])
            except Refusal:
                failed.append(i)
        return fit_response(dict(scope,status="CHECKED",passed=not failed,failed=failed,
                                 assertions=len(conditions)),limit)
    if mode=="page":
        return fragment(raw,args.get("offset",0),dict(scope,status="PAGE"),limit)
    full=dict(scope,status="READ",value=obj)
    if len(encode(full))<=limit:
        return full
    preview=dict(scope,status="PARTIAL",next="Select a child path or use page mode to recover the complete JSON.")
    space=limit-len(encode(preview))-32
    if space>160:
        summary=outline(obj,space)
        if len(encode(summary))<=space:
            preview["outline"]=summary
    return fit_response(preview,limit)
