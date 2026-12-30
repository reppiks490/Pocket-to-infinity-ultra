"""Optional operator-local typed evidence ledger. Hash integrity is not attestation."""
from __future__ import annotations
import argparse, gzip, hashlib, io, json, os, re, sys, tempfile, stat, math
from datetime import datetime, timezone
from pathlib import Path
from pocket_executor import Refused, canonical, digest

SCHEMA="pocket.evidence-ledger/1"
MAX_BYTES=16_000_000
MAX_RUNTIME_FILES=256  # Include extension modules and the offline source index. Workflow limits are unchanged.
HEX=re.compile(r"[0-9a-f]{64}\Z")
ROUTE=re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,99}\Z")
IDENT=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z")
STATUSES={"EXECUTED","REFUSED","UNBOUND","PROVIDER_FAILED","READY_TO_TEST","WORKFLOW_EXECUTED","WORKFLOW_PARTIAL","WORKFLOW_PLANNED","WORKFLOW_PAUSED","WORKFLOW_CANCELLED"}
WORKFLOW_RESULTS={"WORKFLOW_EXECUTED","WORKFLOW_PARTIAL","WORKFLOW_PAUSED"}
STEP_TERMINAL={"EXECUTED","BRANCH_SKIPPED","DEPENDENCY_SKIPPED"}
STEP_FAILURES={"DEPENDENCY_FAILED","WORKFLOW_LIMIT","REFERENCE_FAILED","WORKFLOW_RESULT_LIMIT"}
GRADES={"local_compute","observed_public_read","mixed_step_receipts"}
CAPTURES={"runtime","fixture","external_import"}
FIELDS={"request_id","route","mode","status","attempted","capture_class","evidence_class","started_at","finished_at","duration_ms","input_sha256","result_sha256","workflow_sha256","declared_grade","steps","pending","replayed_steps","checkpoint_sha256","route_kind","named_outputs","named_output_status","named_output_summary","named_output_value_bytes"}
def ensure(ok,msg="Invalid evidence record"):
    if not ok: raise Refused(msg)
def ishash(v): return isinstance(v,str) and HEX.fullmatch(v) is not None
def identifier(v,pattern):return isinstance(v,str) and pattern.fullmatch(v) is not None
def time_value(v):
    ensure(isinstance(v,str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])",v) is not None,"Invalid timestamp")
    try:
        d=datetime.fromisoformat(v.replace("Z","+00:00"))
        return d.astimezone(timezone.utc)
    except (ValueError,OverflowError): raise Refused("Invalid timestamp") from None
def now():return datetime.now(timezone.utc).isoformat()
def read_snapshot(path):
    """Read one bounded regular-file identity; refuse replaced or moving snapshots."""
    p=Path(path);fd=None
    def identity(v):return (v.st_dev,v.st_ino,v.st_size,v.st_mtime_ns,v.st_ctime_ns)
    try:
        before=p.lstat()
        ensure(stat.S_ISREG(before.st_mode) and before.st_size<=MAX_BYTES,"Evidence file missing, unsafe or oversized")
        fd=os.open(p,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0)|getattr(os,"O_BINARY",0))
        opened=os.fstat(fd)
        ensure(stat.S_ISREG(opened.st_mode) and identity(opened)==identity(before) and opened.st_size<=MAX_BYTES,"Evidence file changed during opening")
        with os.fdopen(fd,"rb") as f:
            fd=None;raw=f.read(MAX_BYTES+1);after=os.fstat(f.fileno())
            ensure(len(raw)<=MAX_BYTES and len(raw)==opened.st_size and identity(after)==identity(opened),"Evidence file changed or exceeded bound during read")
        ensure(identity(p.lstat())==identity(opened),"Evidence path changed during read")
        return raw
    except OSError:raise Refused("Evidence file missing, unsafe or changed") from None
    finally:
        if fd is not None:os.close(fd)
def read_json(path):
    def unique(pairs):
        d={}
        for k,v in pairs:
            ensure(k not in d,"Duplicate JSON keys refused")
            d[k]=v
        return d
    try:
        v=json.loads(read_snapshot(path).decode("utf-8","strict"),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Refused("Non-finite JSON")))
        todo=[(v,0)]
        while todo:
            x,depth=todo.pop();ensure(depth<=64,"Evidence JSON nesting exceeds bound")
            if isinstance(x,str):x.encode("utf-8","strict")
            elif isinstance(x,dict):
                for k,y in x.items():k.encode("utf-8","strict");todo.append((y,depth+1))
            elif isinstance(x,list):todo.extend((y,depth+1) for y in x)
            elif type(x) is float:ensure(math.isfinite(x),"Non-finite JSON")
        return v
    except (ValueError,UnicodeError,RecursionError,OverflowError):raise Refused("Invalid evidence JSON") from None

def embedded_catalog_snapshot(stub, path):
    """Read the exact registry page when the gzip is a compact index stub."""
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(stub),mode="rb") as stream:
            raw=stream.read(32_000_001)
        ensure(len(raw)<=32_000_000,"Bundled catalog exceeds bound")
        doc=json.loads(raw)
        ensure(isinstance(doc,dict),"Invalid bundled catalog")
        if doc.get("embedded_galaxy_index") is not True:return None
        page=read_snapshot(path.parent.parent/"Pocket-Galaxy.html")
        text=page.decode("utf-8","strict")
        marker='<script id="snapshot" type="application/json">'
        ensure(text.count(marker)==1,"Missing or ambiguous embedded catalog")
        block=text.split(marker,1)[1]
        ensure("</script>" in block,"Incomplete embedded catalog")
        index=json.loads(block.split("</script>",1)[0])
        ensure(isinstance(index,dict) and isinstance(index.get("fields"),list) and isinstance(index.get("rows"),list) and isinstance(index.get("counts"),dict),"Malformed embedded catalog")
        fields=index["fields"];rows=index["rows"];counts=index["counts"]
        groups={"recipe","tool","skill","repository","plugin","mcp","ecosystem","model","space","dataset","workflow","adapter","frontier","plugin_lead"}
        ensure(fields and fields[0]=="kind" and "name" in fields and all(isinstance(k,str) for k in fields) and len(set(fields))==len(fields),"Malformed embedded catalog fields")
        ensure(groups<=set(counts) and all(type(counts[k]) is int and counts[k]>=0 for k in groups),"Missing embedded catalog counts")
        actual={k:0 for k in groups}
        for row in rows:
            ensure(isinstance(row,list) and 2<=len(row)<=len(fields) and isinstance(row[0],str) and isinstance(row[1],str),"Malformed embedded catalog row")
            if row[0] in actual:actual[row[0]]+=1
        # Compact package stub carries no separate rows for these groups.
        # A future noncompact hybrid should use a separately reviewed schema.
        ensure(all(actual[k]==counts[k] for k in groups),"Incomplete embedded catalog")
        return page
    except (OSError,EOFError,ValueError,UnicodeError,RecursionError,TypeError):
        raise Refused("Invalid bundled or embedded catalog") from None

def runtime_identity(root, catalog=None):
    """Fingerprint actual runtime source bytes, not an asserted Git revision."""
    root=Path(root)
    files={}
    candidates=[p for p in root.glob("*.py") if not p.name.startswith(("test_","live_","demo_"))]
    candidates.extend(root.parent.glob("worker/*-pins.json"))
    candidates.extend(root.glob("task_app.html"))
    rea=(root.parent/"portable"/"REA") if (root.parent/"portable").is_dir() else root.parent.parent/"REA"
    auxiliary=[p for p in (rea/"audits.json",rea/"fallbacks.json",rea/"source-bindings.json",root/"discovery.json") if p.is_file()]
    candidates.extend(auxiliary)
    if catalog is not None:candidates.append(Path(catalog))
    ensure(len(candidates)<=MAX_RUNTIME_FILES,"Runtime file limit exceeded")
    ensure(any(p.name=="pocket_executor.py" for p in candidates),"Missing executor source")
    for p in sorted(candidates):
        ensure(p.is_file() and not p.is_symlink() and p.stat().st_size<=MAX_BYTES,"Unsafe runtime source")
        key=("catalog/"+p.name) if catalog is not None and p==Path(catalog) else ("worker/" if p.suffix==".json" else "execution-bridge/")+p.name
        if p in auxiliary:key="catalog/"+p.name
        ensure(key not in files,"Duplicate runtime source")
        snapshot=read_snapshot(p)
        files[key]=hashlib.sha256(snapshot).hexdigest()
        if catalog is not None and p==Path(catalog):
            page=embedded_catalog_snapshot(snapshot,p)
            if page is not None:
                page_key="catalog/Pocket-Galaxy.html"
                ensure(page_key not in files,"Duplicate runtime source")
                files[page_key]=hashlib.sha256(page).hexdigest()
    # Hash the archived text as one path-sensitive tree. Only include shipped
    # fixed paths, never read through links, and retain the manifest byte cap.
    archive=rea/"upstream"
    if archive.exists():
        ensure(archive.is_dir() and not archive.is_symlink(),"Unsafe source archive")
        members={}
        total=0
        for p in sorted(archive.rglob("*")):
            ensure(not p.is_symlink(),"Linked source archive member")
            if p.is_dir():continue
            ensure(p.is_file() and p.suffix in (".json",".txt") and p.stat().st_size<=196608,
                   "Unsafe source archive member")
            total+=p.stat().st_size
            ensure(total<=MAX_BYTES and len(members)<512,"Source archive exceeds bound")
            members[p.relative_to(archive).as_posix()]=hashlib.sha256(read_snapshot(p)).hexdigest()
        ensure("catalog/source-tree.sha256" not in files,"Duplicate archive identity")
        files["catalog/source-tree.sha256"]=digest(members)
    ensure(len(files)<=MAX_RUNTIME_FILES,"Runtime file limit exceeded")
    return {"runtime_schema":"pocket-runtime/1","python_version":".".join(map(str,sys.version_info[:3])),"files":files,"sha256":digest(files)}

def validate_runtime(v):
    ensure(isinstance(v,dict) and set(v)=={"runtime_schema","python_version","files","sha256"} and v["runtime_schema"]=="pocket-runtime/1")
    ensure(isinstance(v["python_version"],str) and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+",v["python_version"]) is not None)
    files=v["files"];ensure(isinstance(files,dict) and 1<=len(files)<=MAX_RUNTIME_FILES and "execution-bridge/pocket_executor.py" in files)
    ensure(all(re.fullmatch(r"(?:execution-bridge|worker|catalog)/[A-Za-z0-9_.-]{1,100}",k) and ishash(d) for k,d in files.items()))
    ensure(ishash(v["sha256"]) and digest(files)==v["sha256"],"Runtime fingerprint mismatch")

def evidence_class(status,capture,grade):
    if capture=="fixture":return "FIXTURE"
    if capture=="external_import":return "IMPORTED_UNATTESTED"
    if status=="WORKFLOW_PAUSED":return "PAUSED_WORKFLOW_RECEIPT"
    if status not in ("EXECUTED","WORKFLOW_EXECUTED","WORKFLOW_PARTIAL"):return "NO_SUCCESS_RECEIPT"
    return {"local_compute":"LOCAL_COMPUTE_RECEIPT","observed_public_read":"EXTERNAL_READ_RECEIPT","mixed_step_receipts":"MIXED_WORKFLOW_RECEIPT"}[grade]

def _kind_grade(kind,grade):
    return isinstance(kind,str) and {"local_compute":"local_compute","public_read":"observed_public_read"}.get(kind)==grade
def _execution_grade(raw,capture):
    kind=raw.get("route_kind");grade=raw.get("evidence_grade")
    if capture=="runtime" or "route_kind" in raw:
        ensure(_kind_grade(kind,grade),"Execution route kind and evidence grade disagree")
    if capture=="runtime" or "execution_permitted" in raw:
        ensure(raw.get("execution_permitted") is True,"Missing execution admission")
    return kind
_NAMED_KEYS={"named_outputs","named_output_status","named_output_summary","named_output_value_bytes"}
_RAW_NAMED_KEYS={"outputs","output_status","output_summary","output_value_bytes"}
_OUTPUT_NAME=re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,31}\Z")
def _output_selector(row):
    ensure(isinstance(row,dict) and identifier(row.get("name"),_OUTPUT_NAME) and identifier(row.get("step"),_OUTPUT_NAME),"Invalid named output selector")
    path=row.get("path")
    ensure(isinstance(path,str) and len(path)<=512 and (not path or path.startswith("/")) and not re.search(r"~(?![01])",path),"Invalid output pointer")
    return {k:row[k] for k in ("name","step","path")}
def _output_stats(rows):
    available=sum(x["status"]=="AVAILABLE" for x in rows)
    pending=sum(x["status"]=="PENDING" for x in rows)
    unavailable=len(rows)-available-pending
    status="OUTPUTS_COMPLETE" if available==len(rows) else "OUTPUTS_PENDING" if pending and not unavailable else "OUTPUTS_PARTIAL" if available or pending else "OUTPUTS_UNAVAILABLE"
    return status,{"total":len(rows),"available":available,"pending":pending,"unavailable":unavailable}
def _derive_named_outputs(selectors,steps,pending):
    from analytics import pointer
    from workflow import MAX_OUTPUT_BYTES,MAX_OUTPUTS
    ensure(isinstance(selectors,list) and 1<=len(selectors)<=MAX_OUTPUTS,"Invalid named output collection")
    seen=set();used=0;projected=[];raw_rows=[]
    for selector in selectors:
        one=_output_selector(selector);name=one["name"];step=one["step"]
        ensure(name not in seen,"Duplicate named output");seen.add(name)
        if step not in steps:
            ensure(isinstance(pending,list) and step in pending,"Unknown named output step")
            one["status"]="PENDING"
        elif steps[step]["status"]!="EXECUTED":
            one.update(status="STEP_UNAVAILABLE",step_status=steps[step]["status"])
        else:
            ensure("result" in steps[step],"Delivered step value required to derive named output")
            try:value=canonical(pointer(steps[step]["result"],one["path"]))
            except (Refused,KeyError,ValueError,TypeError,OverflowError,RecursionError):one["status"]="REFERENCE_FAILED"
            else:
                if used+len(value)>MAX_OUTPUT_BYTES:one["status"]="OUTPUT_LIMIT"
                else:
                    used+=len(value);one["status"]="AVAILABLE"
                    raw_rows.append({**one,"value":json.loads(value)})
                    projected.append({**one,"value_sha256":hashlib.sha256(value).hexdigest(),"value_bytes":len(value)})
                    continue
        raw_rows.append(one.copy());projected.append(one.copy())
    status,summary=_output_stats(projected)
    return {"named_outputs":projected,"named_output_status":status,"named_output_summary":summary,"named_output_value_bytes":used},raw_rows
def _validate_named_projection(r):
    from workflow import MAX_OUTPUTS,MAX_OUTPUT_BYTES
    keys=_NAMED_KEYS&set(r)
    if not keys:return
    ensure(keys==_NAMED_KEYS and r["status"] in WORKFLOW_RESULTS,"Unexpected/incomplete named output projection")
    rows=r["named_outputs"];ensure(isinstance(rows,list) and 1<=len(rows)<=MAX_OUTPUTS)
    steps={x["id"]:x["status"] for x in r["steps"]};pending=r.get("pending");seen=set();used=0
    for row in rows:
        selector=_output_selector(row);name=selector["name"];step=selector["step"];status=row.get("status")
        ensure(name not in seen,"Duplicate named output");seen.add(name);base={"name","step","path","status"}
        if status=="PENDING":ensure(set(row)==base and step not in steps and isinstance(pending,list) and step in pending)
        elif status=="STEP_UNAVAILABLE":ensure(set(row)==base|{"step_status"} and step in steps and steps[step]!="EXECUTED" and row["step_status"]==steps[step])
        elif status=="AVAILABLE":
            ensure(set(row)==base|{"value_sha256","value_bytes"} and steps.get(step)=="EXECUTED" and ishash(row["value_sha256"]) and type(row["value_bytes"]) is int and 1<=row["value_bytes"]<=MAX_OUTPUT_BYTES)
            used+=row["value_bytes"]
        else:ensure(status in ("OUTPUT_LIMIT","REFERENCE_FAILED") and set(row)==base and steps.get(step)=="EXECUTED")
    status,summary=_output_stats(rows)
    ensure(type(r["named_output_value_bytes"]) is int and r["named_output_value_bytes"]==used<=MAX_OUTPUT_BYTES and r["named_output_status"]==status and isinstance(r["named_output_summary"],dict) and all(type(v)is int for v in r["named_output_summary"].values()) and r["named_output_summary"]==summary,"Named output summary mismatch")

def validate_projection(r):
    ensure(isinstance(r,dict) and not set(r)-FIELDS)
    required={"request_id","route","mode","status","attempted","capture_class","evidence_class","started_at"}
    ensure(required<=set(r) and identifier(r["request_id"],IDENT) and identifier(r["route"],ROUTE))
    status=r["status"];capture=r["capture_class"];grade=r.get("declared_grade")
    ensure(status in STATUSES and capture in CAPTURES and r["mode"] in ("plan","execute") and type(r["attempted"]) is bool)
    started=time_value(r["started_at"])
    if "finished_at" in r:ensure(time_value(r["finished_at"])>=started,"Receipt clock inversion")
    if "duration_ms" in r:ensure(type(r["duration_ms"]) is int and 0<=r["duration_ms"]<=86400000,"Invalid duration")
    for k in ("input_sha256","result_sha256","workflow_sha256"):
        if k in r:ensure(ishash(r[k]),"Invalid digest")
    if status=="EXECUTED" or status in WORKFLOW_RESULTS:
        ensure(r["mode"]=="execute" and {"input_sha256","result_sha256","finished_at","duration_ms","declared_grade"}<=set(r))
        ensure(grade in GRADES and ((status=="EXECUTED" and grade!="mixed_step_receipts" and r["attempted"]) or (status!="EXECUTED" and grade=="mixed_step_receipts")))
    else:ensure(grade is None and "result_sha256" not in r,"Non-success receipt cannot claim result")
    if "route_kind" in r:ensure(status=="EXECUTED" and _kind_grade(r["route_kind"],grade),"Execution route kind and evidence grade disagree")
    if status in ("READY_TO_TEST","WORKFLOW_PLANNED","UNBOUND","WORKFLOW_CANCELLED"):ensure(not r["attempted"],"Nonexecution cannot claim attempt")
    if status in WORKFLOW_RESULTS:
        steps=r.get("steps");ensure(isinstance(steps,list) and 1<=len(steps)<=128 and "workflow_sha256" in r)
        ensure(r["route"]=="workflow" and r["input_sha256"]==r["workflow_sha256"],"Workflow identity mismatch")
        seen=set();request_ids=set()
        for s in steps:
            ensure(isinstance(s,dict) and {"id","status","attempted"}<=set(s) and set(s)<={"id","status","attempted","route","result_sha256","route_kind","declared_grade","request_id","started_at","finished_at","duration_ms","input_sha256"})
            ensure(identifier(s["id"],IDENT) and s["id"] not in seen and s["status"] in {"EXECUTED","REFUSED","UNBOUND","PROVIDER_FAILED"}|STEP_FAILURES|STEP_TERMINAL and type(s["attempted"]) is bool)
            seen.add(s["id"])
            if "route" in s:ensure(identifier(s["route"],ROUTE))
            # New projections retain optional runtime step identity and temporal
            # provenance. Old ledger bytes without these fields stay valid.
            if "request_id" in s:
                ensure(identifier(s["request_id"],IDENT) and s["request_id"]!=r["request_id"] and s["request_id"] not in request_ids,"Invalid or repeated step receipt identity")
                request_ids.add(s["request_id"])
            if "started_at" in s:
                step_start=time_value(s["started_at"])
                ensure(started<=step_start<=time_value(r["finished_at"]),"Step start outside workflow clock")
            if "finished_at" in s:
                ensure("started_at" in s and time_value(s["started_at"])<=time_value(s["finished_at"])<=time_value(r["finished_at"]),"Step finish outside workflow clock")
            if "duration_ms" in s:
                ensure(type(s["duration_ms"]) is int and 0<=s["duration_ms"]<=86400000,"Invalid step duration")
            if "input_sha256" in s:ensure(ishash(s["input_sha256"]),"Invalid step input digest")
            if "result_sha256" in s:ensure(ishash(s["result_sha256"]) and s["status"] in ("EXECUTED","WORKFLOW_RESULT_LIMIT"),"Unexpected step result digest")
            if s["status"]=="EXECUTED":ensure(s["attempted"] and "result_sha256" in s)
            if "route_kind" in s or "declared_grade" in s:
                ensure(s["status"]=="EXECUTED" and _kind_grade(s.get("route_kind"),s.get("declared_grade")),"Step route kind and grade disagree")
            if s["status"] in ("BRANCH_SKIPPED","DEPENDENCY_SKIPPED"):ensure(not s["attempted"] and "result_sha256" not in s,"Skipped step cannot claim execution")
        ensure(r["attempted"]==any(s["attempted"] for s in steps),"Workflow attempt mismatch")
        clean=all(s["status"] in STEP_TERMINAL for s in steps)
        ensure((status!="WORKFLOW_PARTIAL")==clean,"Workflow outcome mismatch")
        modern="pending" in r or "replayed_steps" in r or "checkpoint_sha256" in r
        if modern:
            pending=r.get("pending");replayed=r.get("replayed_steps")
            ensure(isinstance(pending,list) and len(pending)+len(steps)<=128 and all(identifier(x,IDENT) and x not in seen for x in pending) and len(set(pending))==len(pending),"Invalid workflow pending identities")
            ensure(type(replayed)is int and 0<=replayed<len(steps),"Invalid replayed prefix count")
            if status=="WORKFLOW_EXECUTED":ensure(not pending and "checkpoint_sha256" not in r,"Completed workflow has pending steps")
            if status=="WORKFLOW_PAUSED":
                ensure(pending and ishash(r.get("checkpoint_sha256")),"Paused workflow requires checkpoint and pending work")
                completed=[{"id":x["id"],"status":x["status"],"result_sha256":x.get("result_sha256") if x["status"]=="EXECUTED" else None} for x in steps]
                body={"runtime":"portable_python_v1","workflow_sha256":r["workflow_sha256"],"completed":completed}
                ensure(digest(body)==r["checkpoint_sha256"],"Checkpoint prefix mismatch")
            if status=="WORKFLOW_PARTIAL":ensure("checkpoint_sha256" not in r,"Failed workflow cannot claim resumable checkpoint")
        else:ensure(status!="WORKFLOW_PAUSED" and all(x["status"] not in {"BRANCH_SKIPPED","DEPENDENCY_SKIPPED"} for x in steps),"Missing workflow progress metadata")
    elif status=="WORKFLOW_CANCELLED":
        pending=r.get("pending")
        ensure(r["route"]=="workflow" and r["mode"]=="execute" and ishash(r.get("workflow_sha256")) and isinstance(pending,list) and 1<=len(pending)<=128 and all(identifier(x,IDENT) for x in pending) and len(set(pending))==len(pending) and not {"steps","replayed_steps","checkpoint_sha256","input_sha256"}&set(r),"Invalid cancelled workflow")
    else:ensure(not {"steps","pending","replayed_steps","checkpoint_sha256"}&set(r),"Unexpected workflow progress metadata")
    _validate_named_projection(r)
    ensure(r["evidence_class"]==evidence_class(status,capture,grade),"Evidence classification mismatch")

def project(raw,capture):
    ensure(isinstance(raw,dict) and capture in CAPTURES)
    # The bridge flags are retained as strict admission requirements, not implicit grants.
    ensure(all(raw.get(k) is False for k in ("production_write_authorized","paid_call_authorized","trading_authorized")),"Unrecognized execution authority")
    r={k:raw[k] for k in ("request_id","route","mode","status","attempted","started_at","finished_at","duration_ms","input_sha256","result_sha256","workflow_sha256") if k in raw}
    status=r.get("status")
    ensure(status in WORKFLOW_RESULTS or not _RAW_NAMED_KEYS&set(raw),"Named outputs require workflow receipt")
    if status=="EXECUTED":
        ensure("result" in raw and raw.get("result_sha256")==digest(raw["result"]),"Result hash mismatch")
        kind=_execution_grade(raw,capture)
        if kind is not None:r["route_kind"]=kind
    elif status not in WORKFLOW_RESULTS:ensure("result" not in raw,"Non-success receipt cannot carry result")
    if status in WORKFLOW_RESULTS:
        steps=raw.get("steps")
        ensure(isinstance(steps,list) and raw.get("result_sha256")==digest(steps),"Workflow result hash mismatch")
        r["steps"]=[]
        for s in steps:
            ensure(isinstance(s,dict) and set(s)=={"id","receipt"} and isinstance(s["receipt"],dict))
            v=s["receipt"]
            flags=("production_write_authorized","paid_call_authorized","trading_authorized")
            ensure(all(k not in v or v[k] is False for k in flags),"Unrecognized step execution authority")
            if v.get("status")!="EXECUTED":
                ensure("result" not in v and ("result_sha256" not in v or v.get("status")=="WORKFLOW_RESULT_LIMIT"),"Unexpected failed step result")
            row={"id":s["id"],"status":v.get("status"),"attempted":v.get("attempted")}
            for k in ("route","result_sha256","request_id","started_at","finished_at","duration_ms","input_sha256"):
                if k in v:row[k]=v[k]
            if v.get("status")=="EXECUTED":
                ensure(all(v.get(k) is False for k in ("production_write_authorized","paid_call_authorized","trading_authorized")),"Unrecognized step execution authority")
                ensure("result" in v and v.get("result_sha256")==digest(v["result"]),"Step result hash mismatch")
                kind=_execution_grade(v,capture)
                if kind is not None:row.update({"route_kind":kind,"declared_grade":v["evidence_grade"]})
            r["steps"].append(row)
        raw_keys=_RAW_NAMED_KEYS&set(raw)
        if raw_keys:
            ensure({"outputs","output_value_bytes"}<=raw_keys and ("output_status" in raw)==("output_summary" in raw),"Incomplete named output receipt")
            named,expected=_derive_named_outputs(raw["outputs"],{x["id"]:x["receipt"] for x in steps},raw.get("pending"))
            ensure(canonical(raw["outputs"])==canonical(expected),"Named output does not match delivered step value/status")
            ensure(type(raw["output_value_bytes"]) is int and raw["output_value_bytes"]==named["named_output_value_bytes"],"Named output byte count mismatch")
            if "output_summary" in raw:
                ensure(canonical(raw["output_summary"])==canonical(named["named_output_summary"]) and raw["output_status"]==named["named_output_status"],"Named output summary mismatch")
            r.update(named)
        for k in ("pending","replayed_steps"):
            if k in raw:r[k]=raw[k]
        if "checkpoint" in raw:
            cp=raw["checkpoint"]
            ensure(isinstance(cp,dict) and set(cp)=={"runtime","workflow_sha256","completed","checkpoint_sha256"} and cp["checkpoint_sha256"]==digest({k:v for k,v in cp.items() if k!="checkpoint_sha256"}),"Invalid checkpoint envelope")
            r["checkpoint_sha256"]=cp["checkpoint_sha256"]
    elif status=="WORKFLOW_CANCELLED":
        ensure(raw.get("steps")==[] and "checkpoint" not in raw,"Cancelled workflow cannot claim steps")
        r["pending"]=raw.get("pending")
    grade=raw.get("evidence_grade")
    if grade is not None:r["declared_grade"]=grade
    r["capture_class"]=capture
    try:r["evidence_class"]=evidence_class(status,capture,grade)
    except KeyError:raise Refused("Invalid evidence grade") from None
    validate_projection(r);return r

def genesis(runtime):return digest({"schema":SCHEMA,"runtime":runtime})
def verify_manifest(m,expected_head=None):
    ensure(isinstance(m,dict) and set(m)=={"schema","runtime","entries","head"} and m["schema"]==SCHEMA)
    validate_runtime(m["runtime"])
    ensure(isinstance(m["entries"],list) and len(m["entries"])<=50000)
    head=genesis(m["runtime"]);ids=set();prev_time=None;counts={}
    for i,e in enumerate(m["entries"],1):
        ensure(isinstance(e,dict) and set(e)=={"sequence","previous","captured_at","receipt","entry_sha256"})
        ensure(type(e["sequence"]) is int and e["sequence"]==i and e["previous"]==head and ishash(e["entry_sha256"]))
        receipt=e["receipt"];validate_projection(receipt)
        d=time_value(e["captured_at"])
        ensure((prev_time is None or d>=prev_time) and d>=time_value(receipt.get("finished_at",receipt["started_at"])),"Ledger clock inversion")
        prev_time=d
        ensure(receipt["request_id"] not in ids,"Duplicate receipt identity");ids.add(receipt["request_id"])
        ensure(digest({k:v for k,v in e.items() if k!="entry_sha256"})==e["entry_sha256"],"Receipt chain mismatch")
        head=e["entry_sha256"];key=receipt["evidence_class"];counts[key]=counts.get(key,0)+1
    ensure(m["head"]==head,"Stored head mismatch")
    if expected_head is not None:ensure(ishash(expected_head) and expected_head==head,"Expected head mismatch")
    return {"schema":SCHEMA,"head":head,"count":len(m["entries"]),"classes":counts,"external_head_pinned":expected_head is not None,"authenticity_proven":False}

def replay_result(manifest,expected_head,request_id,value):
    ensure(ishash(expected_head),"Expected head required")
    verify_manifest(manifest,expected_head)
    for e in manifest["entries"]:
        r=e["receipt"]
        if r["request_id"]==request_id:
            ensure("result_sha256" in r,"No result digest to compare")
            workflow=r["status"] in WORKFLOW_RESULTS
            coverage=("UNKNOWN_PROGRESS" if "pending" not in r else "COMPLETE_WORKFLOW" if r["status"]=="WORKFLOW_EXECUTED" and not r["pending"] else "PARTIAL_WORKFLOW") if workflow else "DIRECT_RESULT"
            return {"request_id":request_id,"hash_matches":digest(value)==r["result_sha256"],"evidence_class":r["evidence_class"],
                    "comparison_basis":"EXACT_WORKFLOW_RECEIPT_ENVELOPE_DIGEST" if workflow else "EXACT_DIRECT_RESULT_DIGEST",
                    "digest_profile":"python_json_sorted_utf8_v1","coverage":coverage,"result_values_replayed":False,
                    "provider_reexecuted":False,"authenticity_proven":False}
    raise Refused("Receipt not found")


def _receipt_by_id(manifest,expected_head,request_id):
    ensure(ishash(expected_head) and identifier(request_id,IDENT),"Expected head and receipt identity required")
    verify_manifest(manifest,expected_head)
    for entry in manifest["entries"]:
        if entry["receipt"]["request_id"]==request_id:return entry["receipt"]
    raise Refused("Receipt not found")
def replay_step_result(manifest,expected_head,request_id,step_id,value):
    """Exact digest check for a delivered workflow step, not its envelope."""
    r=_receipt_by_id(manifest,expected_head,request_id)
    ensure(r["status"] in WORKFLOW_RESULTS and identifier(step_id,IDENT),"Workflow step receipt required")
    step=next((v for v in r["steps"] if v["id"]==step_id),None)
    ensure(step is not None and step["status"]=="EXECUTED" and ishash(step.get("result_sha256")),"No delivered step result digest")
    complete=r["status"]=="WORKFLOW_EXECUTED" and r.get("pending")==[]
    return {"request_id":request_id,"step_id":step_id,"route":step.get("route"),
            "comparison_basis":"EXACT_STEP_RESULT_DIGEST","digest_profile":"python_json_sorted_utf8_v1",
            "coverage":"COMPLETE_WORKFLOW" if complete else "PARTIAL_WORKFLOW",
            "workflow_status":r["status"],"hash_matches":digest(value)==step["result_sha256"],
            "evidence_class":r["evidence_class"],"provider_reexecuted":False,"authenticity_proven":False}
def replay_workflow_results(manifest,expected_head,request_id,values):
    """Verify supplied ordered delivered step values without replaying or attesting execution."""
    r=_receipt_by_id(manifest,expected_head,request_id)
    ensure(r["status"] in WORKFLOW_RESULTS,"Workflow receipt required")
    ensure(isinstance(values,list) and len(values)<=128,"Expected bounded ordered step result list")
    supplied={};order=[]
    for row in values:
        ensure(isinstance(row,dict) and set(row)=={"id","value"} and identifier(row["id"],IDENT) and row["id"] not in supplied,"Invalid or repeated supplied step identity")
        supplied[row["id"]]=row["value"];order.append(row["id"])
    expected={x["id"]:x["result_sha256"] for x in r["steps"] if x["status"]=="EXECUTED"}
    ids=list(expected)
    missing=[k for k in ids if k not in supplied];unexpected=[k for k in order if k not in expected]
    compared=[{"id":k,"hash_matches":digest(supplied[k])==expected[k]} for k in ids if k in supplied]
    mismatches=[x["id"] for x in compared if not x["hash_matches"]]
    ordered=order==ids
    all_match=bool(ids) and ordered and not mismatches
    coverage="UNKNOWN_PROGRESS" if "pending" not in r else "COMPLETE_WORKFLOW" if r["status"]=="WORKFLOW_EXECUTED" and not r["pending"] else "PARTIAL_WORKFLOW"
    complete=all_match and coverage=="COMPLETE_WORKFLOW"
    comparison="DIFFERENT" if mismatches else "COMPLETE_RESULT_MATCH" if complete else "PARTIAL_RESULT_MATCH" if all_match else "NOT_COMPARABLE"
    return {"request_id":request_id,"comparison":comparison,"comparison_basis":"ORDERED_DELIVERED_STEP_RESULT_DIGESTS",
            "digest_profile":"python_json_sorted_utf8_v1","coverage":coverage,"workflow_status":r["status"],
            "ordered_identity_match":ordered,"all_delivered_values_match":all_match,"complete_delivered_values_match":complete,
            "delivered_step_ids":ids,"missing_step_ids":missing,"unexpected_step_ids":unexpected,
            "non_delivered_steps":[{"id":x["id"],"status":x["status"]} for x in r["steps"] if x["status"]!="EXECUTED"],
            "pending_step_ids":r.get("pending"),"compared_step_count":len(compared),"step_checks":compared,"mismatched_step_ids":mismatches,
            "evidence_class":r["evidence_class"],"provider_reexecuted":False,"independent_replay_proven":False,"authenticity_proven":False}
def replay_named_outputs(manifest,expected_head,request_id,values):
    """Re-derive redacted selectors from independently pinned delivered values."""
    r=_receipt_by_id(manifest,expected_head,request_id)
    ensure(_NAMED_KEYS<=set(r),"No named output evidence retained")
    steps_replay=replay_workflow_results(manifest,expected_head,request_id,values)
    comparable=steps_replay["all_delivered_values_match"]
    observed=None
    if comparable:
        supplied={x["id"]:x["value"] for x in values}
        steps={x["id"]:{"status":x["status"],**({"result":supplied[x["id"]]} if x["status"]=="EXECUTED" else {})} for x in r["steps"]}
        observed,_=_derive_named_outputs(r["named_outputs"],steps,r.get("pending"))
    matched=comparable and all(observed[k]==r[k] for k in _NAMED_KEYS)
    complete=matched and steps_replay["complete_delivered_values_match"] and r["named_output_status"]=="OUTPUTS_COMPLETE"
    return {"request_id":request_id,"comparison":"COMPLETE_NAMED_OUTPUT_MATCH" if complete else "INCOMPLETE_NAMED_OUTPUT_MATCH" if matched else "DIFFERENT" if comparable else "NOT_COMPARABLE",
            "comparison_basis":"PINNED_STEP_DIGESTS_AND_NAMED_OUTPUT_PROJECTION","digest_profile":"python_json_sorted_utf8_v1","workflow_status":r["status"],
            "named_output_status":r["named_output_status"],"named_output_summary":r["named_output_summary"],"named_output_projection_matches":matched,"complete_named_outputs_match":complete,
            "step_value_comparison":steps_replay["comparison"],"selector_intent_proven":False,"output_selection_bound_to_workflow_plan":False,
            "provider_reexecuted":False,"independent_replay_proven":False,"authenticity_proven":False}

def _safe_integer_json(value,depth=0):
    """Intersection of Python and JS canonical JSON, not a full JCS implementation."""
    ensure(depth<=64,"Cross-runtime value nesting exceeds bound")
    if value is None or type(value) is bool:return value
    if type(value) in (int,float):
        ensure(abs(value)<=2**53-1 and math.isfinite(value) and value==int(value) and not (type(value)is float and value==0 and math.copysign(1,value)<0),"Fractional, signed-zero or unsafe integer value outside cross-runtime profile")
        return int(value)
    if isinstance(value,str):
        try:value.encode("utf-8","strict")
        except UnicodeError:raise Refused("Invalid Unicode value") from None
        return value
    if isinstance(value,list):return [_safe_integer_json(x,depth+1) for x in value]
    ensure(isinstance(value,dict) and all(isinstance(k,str) and k.isascii() for k in value),"Only ASCII object keys in cross-runtime profile")
    return {k:_safe_integer_json(v,depth+1) for k,v in value.items()}
def compare_worker_local(manifest,expected_head,request_id,python_value,worker_raw,worker_raw_sha256):
    """Two independently supplied pins, no execution or source attestation.
    Exact Worker digest verification is restricted to safe integral JSON and ASCII keys.
    Python original result must match its own receipt before numeric normalization.
    """
    r=_receipt_by_id(manifest,expected_head,request_id)
    ensure(r["status"]=="EXECUTED" and r.get("route_kind")=="local_compute" and r.get("declared_grade")=="local_compute" and r["route"]!="workflow","Current direct local result required")
    ensure(digest(python_value)==r["result_sha256"],"Python result digest mismatch")
    ensure(type(worker_raw)is bytes and len(worker_raw)<=2_000_000 and ishash(worker_raw_sha256) and hashlib.sha256(worker_raw).hexdigest()==worker_raw_sha256,"Worker receipt byte pin mismatch")
    from security_boundary import parse_provider_json
    try:w=parse_provider_json(worker_raw)
    except (ValueError,TypeError,UnicodeError,OverflowError):raise Refused("Invalid Worker receipt JSON") from None
    ensure(isinstance(w,dict) and w.get("status")=="EXECUTED" and w.get("attempted") is True and w.get("evidence_grade")=="bundled_or_local_compute" and identifier(w.get("request_id"),IDENT) and identifier(w.get("route"),ROUTE) and w["route"]!="workflow" and all(w.get(k) is False for k in ("production_write_authorized","paid_call_authorized","trading_authorized")) and "result" in w and ishash(w.get("result_sha256")) and ishash(w.get("input_sha256")),"Worker direct local receipt required")
    wn=_safe_integer_json(w["result"]);pn=_safe_integer_json(python_value)
    ensure(digest(wn)==w["result_sha256"],"Worker result digest mismatch")
    same_route=r["route"]==w["route"];same_input=r["input_sha256"]==w["input_sha256"];comparable=same_route and same_input
    return {"comparison":("MATCH" if digest(pn)==digest(wn) else "DIFFERENT") if comparable else "NOT_COMPARABLE",
            "comparison_basis":"SAFE_INTEGER_JSON_ASCII_KEY_PROFILE","same_exact_input_digest":same_input,"same_route":same_route,
            "python_result_digest_verified":True,"worker_result_digest_verified":True,"worker_receipt_byte_pin_verified":True,
            "python_request_id":request_id,"worker_request_id":w["request_id"],"worker_receipt_sha256":worker_raw_sha256,
            "python_evidence_class":r["evidence_class"],"worker_evidence_class":"EXTERNALLY_SUPPLIED_UNATTESTED",
            "provider_reexecuted":False,"independent_replay_proven":False,"authenticity_proven":False}

def compare_results(left,left_head,left_id,right,right_head,right_id):
    """Compare two separately pinned receipt observations, never merge/promote their evidence."""
    ensure(ishash(left_head) and ishash(right_head),"Both independently retained heads required")
    verify_manifest(left,left_head);verify_manifest(right,right_head)
    def select(m,rid):
        ensure(identifier(rid,IDENT),"Invalid receipt identity")
        matches=[e["receipt"] for e in m["entries"] if e["receipt"]["request_id"]==rid]
        ensure(len(matches)==1,"Receipt not found")
        return matches[0]
    a,b=select(left,left_id),select(right,right_id)
    same_input=(a["route"]==b["route"] and a["mode"]==b["mode"]=="execute" and a["status"]==b["status"] and ishash(a.get("input_sha256")) and a["input_sha256"]==b.get("input_sha256") and ishash(a.get("result_sha256")) and ishash(b.get("result_sha256")))
    comparable=same_input and a["status"]=="EXECUTED" and a["route"]!="workflow"
    comparison=("MATCH" if a["result_sha256"]==b["result_sha256"] else "DIFFERENT") if comparable else "NOT_COMPARABLE"
    basis="EXACT_RESULT_DIGEST" if a["route"]!="workflow" and b["route"]!="workflow" else "ORDERED_WORKFLOW_STEP_RESULTS"
    coverage="DIRECT_RESULT" if comparable else "INCOMPLETE_OR_UNKNOWN"
    envelope="NOT_APPLICABLE";step_comparison="NOT_COMPARABLE";differing=[];step_count=0
    step_input_comparison="NOT_APPLICABLE";input_count=0;input_differing=[];input_missing=[]
    if basis=="ORDERED_WORKFLOW_STEP_RESULTS":
        # Workflow result_sha256 binds the entire receipt envelope: request IDs,
        # timestamps and durations differ on two otherwise equivalent runs.
        # Never represent an envelope difference as a result-value difference.
        envelope="NOT_COMPARABLE";step_input_comparison="NOT_COMPARABLE"
        if same_input and a["status"] in WORKFLOW_RESULTS and a.get("workflow_sha256")==b.get("workflow_sha256"):
            envelope="MATCH" if a["result_sha256"]==b["result_sha256"] else "DIFFERENT"
            # Legacy manifests omit progress metadata. Their exact envelope digest
            # is valid but cannot establish comparable coverage.
            if "pending" in a and "pending" in b and a["pending"]==b["pending"]:
                x,y=a["steps"],b["steps"]
                if [v["id"] for v in x]==[v["id"] for v in y]:
                    def signature(v):
                        # Only successful step values were delivered. A result-limit
                        # digest is retained in the evidence record but not compared
                        # as successful output. Do not confuse no-result skips/fails
                        # with an observed result digest.
                        return (v["status"],v.get("route"),v.get("result_sha256") if v["status"]=="EXECUTED" else None)
                    differing=[l["id"] for l,r in zip(x,y) if signature(l)!=signature(r)]
                    step_count=len(x);step_comparison="DIFFERENT" if differing else "MATCH"
                    # Output equality is observational only. A workflow-plan
                    # digest does not prove the resolved inputs to every step.
                    # Older ledgers lacking optional step input digests stay valid
                    # but cannot establish complete resolved-input comparability.
                    for l,r in zip(x,y):
                        if l["status"]!="EXECUTED" and r["status"]!="EXECUTED":continue
                        if l["status"]!="EXECUTED" or r["status"]!="EXECUTED" or not identifier(l.get("route"),ROUTE) or not identifier(r.get("route"),ROUTE) or not ishash(l.get("input_sha256")) or not ishash(r.get("input_sha256")):
                            input_missing.append(l["id"]);continue
                        input_count+=1
                        if l.get("route")!=r.get("route") or l["input_sha256"]!=r["input_sha256"]:input_differing.append(l["id"])
                    if input_count and not input_missing:
                        step_input_comparison="DIFFERENT" if input_differing else "MATCH"
                    if a["status"]=="WORKFLOW_EXECUTED" and not a["pending"]:
                        coverage="COMPLETE"
                        if step_input_comparison=="MATCH":comparison=step_comparison
    return {"comparison":comparison,"comparison_basis":basis,"coverage":coverage,
            "receipt_envelope_comparison":envelope,"step_result_comparison":step_comparison,
            "compared_step_count":step_count,"differing_step_ids":differing,
            "step_input_comparison":step_input_comparison,"compared_step_input_count":input_count,
            "differing_step_input_ids":input_differing,"missing_step_input_ids":input_missing,
            "same_runtime":left["runtime"]==right["runtime"],"same_request_id":left_id==right_id,
            "left_head":left_head,"right_head":right_head,"left_request_id":left_id,"right_request_id":right_id,
            "left_evidence_class":a["evidence_class"],"right_evidence_class":b["evidence_class"],
            "provider_reexecuted":False,"independent_replay_proven":False,"authenticity_proven":False}

def compare_lineage(left,left_head,right,right_head):
    """Compare independently pinned full ledger snapshots without writing either.
    This proves hash-chain relationships only, not that either snapshot is
    authentic or that an observation was independently executed.
    """
    ensure(ishash(left_head) and ishash(right_head),"Both separately pinned heads required")
    verify_manifest(left,left_head);verify_manifest(right,right_head)
    same=left["runtime"]==right["runtime"];x,y=left["entries"],right["entries"]
    common=0;common_head=None
    if same:
        common_head=genesis(left["runtime"])
        for a,b in zip(x,y):
            if a["entry_sha256"]!=b["entry_sha256"]:break
            common+=1;common_head=a["entry_sha256"]
        relation=("IDENTICAL" if len(x)==len(y)==common else
                  "EXTENDS" if len(x)==common else
                  "ROLLBACK" if len(y)==common else "DIVERGED")
    else:relation="NOT_COMPARABLE_RUNTIME"
    def classes(entries):
        counts={}
        for row in entries:
            label=row["receipt"]["evidence_class"]
            counts[label]=counts.get(label,0)+1
        return counts
    suffix_left=classes(x[common:]) if same else {}
    suffix_right=classes(y[common:]) if same else {}
    return {"relation":relation,"same_runtime":same,"append_only":relation in ("IDENTICAL","EXTENDS"),
            "left_head":left_head,"right_head":right_head,"left_entries":len(x),"right_entries":len(y),
            "common_head":common_head,"common_entries":common,
            "left_noncommon_entries":len(x)-common if same else None,
            "right_noncommon_entries":len(y)-common if same else None,
            "removed_entries":len(x)-common if relation=="ROLLBACK" else None,
            "added_entries":len(y)-common if relation=="EXTENDS" else None,
            "left_suffix_classes":suffix_left,"right_suffix_classes":suffix_right,
            "appended_classes":suffix_right if relation=="EXTENDS" else {},
            "provider_reexecuted":False,"independent_replay_proven":False,"authenticity_proven":False}

class EvidenceLedger:
    def __init__(self,path,runtime):
        self.path=Path(path).absolute();self.lock=self.path.with_suffix(self.path.suffix+".lock")
        validate_runtime(runtime);self.runtime=runtime
        ensure(self.path.parent.is_dir() and not self.path.is_symlink(),"Invalid evidence path")
    def read(self,expected_head=None):
        if self.path.exists() or self.path.is_symlink():m=read_json(self.path)
        else:m={"schema":SCHEMA,"runtime":self.runtime,"entries":[],"head":genesis(self.runtime)}
        verify_manifest(m,expected_head)
        ensure(m["runtime"]==self.runtime,"Runtime source changed; start a new ledger")
        return m
    def export(self,expected_head):
        ensure(ishash(expected_head),"Expected head required for verified export")
        return self.read(expected_head)
    def recovery_status(self,prior_head):
        ensure(ishash(prior_head),"Prior pinned head required")
        m=self.read();heads={genesis(m["runtime"]),*(e["entry_sha256"] for e in m["entries"])}
        ensure(prior_head in heads,"Prior head absent from verified chain")
        return {"prior_head":prior_head,"candidate_head":m["head"],"appended_tail":m["head"]!=prior_head,"lock_present":self.lock.exists(),"requires_operator_review":True,"lock_removed":False}
    def append(self,raw,capture,expected_head=None,before_replace=None,after_replace=None):
        r=project(raw,capture)
        try:fd=os.open(self.lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        except FileExistsError:raise Refused("Evidence ledger busy/interrupted; verify stale lock before operator recovery") from None
        temp=None
        try:
            os.write(fd,str(os.getpid()).encode());os.fsync(fd);os.close(fd);fd=None
            m=self.read(expected_head)
            for old in m["entries"]:
                if old["receipt"]["request_id"]==r["request_id"]:
                    ensure(old["receipt"]==r,"Receipt identity replay conflict")
                    return m["head"]
            body={"sequence":len(m["entries"])+1,"previous":m["head"],"captured_at":now(),"receipt":r}
            h=digest(body);m["entries"].append({**body,"entry_sha256":h});m["head"]=h
            verify_manifest(m,h);encoded=canonical(m)+b"\n";ensure(len(encoded)<=MAX_BYTES,"Ledger full; rotate with preserved head")
            f=tempfile.NamedTemporaryFile(mode="wb",prefix=".pocket-evidence-",dir=self.path.parent,delete=False)
            temp=Path(f.name)
            with f:f.write(encoded);f.flush();os.fsync(f.fileno())
            if before_replace:before_replace()
            os.replace(temp,self.path);temp=None
            if after_replace:after_replace()
            if os.name=="posix":
                dfd=os.open(self.path.parent,os.O_RDONLY)
                try:os.fsync(dfd)
                finally:os.close(dfd)
            return h
        finally:
            if fd is not None:os.close(fd)
            if temp is not None:temp.unlink(missing_ok=True)
            self.lock.unlink(missing_ok=True)

def main():
    parser=argparse.ArgumentParser(description="Verify redacted Pocket evidence against a separately pinned head; no tool execution.")
    parser.add_argument("operation",choices=["verify","export","replay","replay-step","replay-workflow","replay-named-outputs","compare-worker-local","inspect-recovery","compare","compare-lineage"])
    parser.add_argument("manifest");parser.add_argument("--expected-head",required=True)
    parser.add_argument("--request-id");parser.add_argument("--result-json");parser.add_argument("--step-id");parser.add_argument("--worker-receipt");parser.add_argument("--worker-receipt-sha256")
    parser.add_argument("--other-manifest");parser.add_argument("--other-head");parser.add_argument("--other-request-id")
    a=parser.parse_args()
    try:
        ensure(ishash(a.expected_head),"Expected head required")
        m=read_json(a.manifest)
        if a.operation=="inspect-recovery":
            verify_manifest(m)
            v=EvidenceLedger(a.manifest,m["runtime"]).recovery_status(a.expected_head)
        else:v=verify_manifest(m,a.expected_head)
        if a.operation=="export":v=m
        elif a.operation=="replay":
            ensure(a.request_id is not None and a.result_json is not None,"Replay requires request and separately supplied result JSON")
            v=replay_result(m,a.expected_head,a.request_id,read_json(a.result_json))
        elif a.operation=="replay-step":
            ensure(a.request_id and a.step_id and a.result_json,"Step replay requires request, step and supplied result")
            v=replay_step_result(m,a.expected_head,a.request_id,a.step_id,read_json(a.result_json))
        elif a.operation=="replay-workflow":
            ensure(a.request_id and a.result_json,"Workflow result replay requires request and ordered supplied step result JSON")
            v=replay_workflow_results(m,a.expected_head,a.request_id,read_json(a.result_json))
        elif a.operation=="replay-named-outputs":
            ensure(a.request_id and a.result_json,"Named output replay requires request and ordered supplied step result JSON")
            v=replay_named_outputs(m,a.expected_head,a.request_id,read_json(a.result_json))
        elif a.operation=="compare-worker-local":
            ensure(a.request_id and a.result_json and a.worker_receipt and ishash(a.worker_receipt_sha256),"Comparison requires separately supplied result and Worker receipt byte pin")
            v=compare_worker_local(m,a.expected_head,a.request_id,read_json(a.result_json),read_snapshot(a.worker_receipt),a.worker_receipt_sha256)
        elif a.operation=="compare-lineage":
            ensure(a.other_manifest and ishash(a.other_head),"Lineage requires two independently pinned full manifests")
            v=compare_lineage(m,a.expected_head,read_json(a.other_manifest),a.other_head)
        elif a.operation=="compare":
            ensure(a.request_id and a.other_manifest and a.other_request_id and ishash(a.other_head),"Comparison requires two receipt identifiers and pinned heads")
            v=compare_results(m,a.expected_head,a.request_id,read_json(a.other_manifest),a.other_head,a.other_request_id)
        print(json.dumps(v,ensure_ascii=True,allow_nan=False))
        return 1 if (a.operation in ("replay","replay-step") and not v["hash_matches"] or a.operation=="replay-workflow" and not v["complete_delivered_values_match"] or a.operation=="replay-named-outputs" and not v["complete_named_outputs_match"] or a.operation=="compare-worker-local" and v["comparison"]=="DIFFERENT" or a.operation=="compare-lineage" and not v["append_only"]) else 0
    except (Refused,ValueError,OSError,TypeError) as exc:
        print(json.dumps({"status":"REFUSED","detail":"Evidence invalid, unavailable or inconsistent"}));return 2
if __name__=="__main__":sys.exit(main())
