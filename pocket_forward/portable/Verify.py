"""Portable manifest verifier, explicit host config and optional pinned stdio smoke."""
import argparse,hashlib,io,json,os,re,stat,subprocess,sys,tempfile,zipfile
from pathlib import Path
class Refused(ValueError):pass
MAX_FILE=64*1024*1024
MAX_TOTAL=128*1024*1024
MAX_FILES=512
REQUIRED_FILES={"Launch.cmd","Launch.command","Launch.py","DesktopSmoke.py","MCPLaunch.py","Verify.py","Pocket-Galaxy.html","README.md","PORTABILITY.md","plugin.json","mcp.json","skills/pocket-execution/SKILL.md","source/execution-bridge/mcp_stdio.py","source/execution-bridge/pocket_executor.py","source/remote-registry.json.gz","source/worker/upstream-pins.json","source/worker/universe-rest-pins.json"}
MANIFEST="SHA256SUMS.txt"
MCP={"type":"stdio","command":"python","args":["-I","-B","${PLUGIN_ROOT}/MCPLaunch.py"],"cwd":"${PLUGIN_ROOT}"}
def req(ok,m="Invalid bundle"):
    if not ok:raise Refused(m)
def ishash(x):return isinstance(x,str) and re.fullmatch(r"[0-9a-f]{64}",x) is not None
def file_hash(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(65536),b""):h.update(b)
    return h.hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def safe_name(x):
    req(isinstance(x,str) and 1<=len(x)<=240 and "\\" not in x and not x.startswith("/"),"Unsafe path")
    for n in x.split("/"):
        req(re.fullmatch(r"[A-Za-z0-9_. -]{1,100}",n) is not None and n not in (".","..") and not n.endswith(("."," ")) and not n.startswith(" "),"Unsafe path component")
        req(n.split(".")[0].rstrip(" ").upper() not in {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))},"Reserved Windows path")
    return x
def safe_stat(m):
    # Reject Windows junction/reparse metadata even for ordinary file/dir modes.
    return (stat.S_ISDIR(m.st_mode) or stat.S_ISREG(m.st_mode)) and not (
        getattr(m,"st_file_attributes",0)&getattr(stat,"FILE_ATTRIBUTE_REPARSE_POINT",0x400))
def preflight_entries(entries):
    req(1<=len(entries)<=MAX_FILES,"Archive entry bound")
    files={};dirs={};total=0
    for i in entries:
        n=safe_name(i.filename)
        req(i.orig_filename==i.filename,"Sanitized or truncated archive member name")
        mode=(i.external_attr>>16)&0o170000
        req(mode in (0,stat.S_IFREG) and not i.is_dir() and not(i.flag_bits&1)
            and not(i.external_attr&0x400)
            and i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),"Unsafe archive member")
        req(0<=i.file_size<=MAX_FILE,"Member cap");total+=i.file_size;req(total<=MAX_TOTAL,"Archive cap")
        parts=n.split("/")
        for j in range(1,len(parts)):
            prefix="/".join(parts[:j]);fold=prefix.casefold()
            req(fold not in files,"File/directory namespace conflict")
            req(fold not in dirs or dirs[fold]==prefix,"Case collision in archive directory")
            dirs[fold]=prefix
        fold=n.casefold()
        req(fold not in dirs,"File/directory namespace conflict")
        req(fold not in files,"Duplicate or case-colliding archive file")
        files[fold]=n
    return entries
def unique(pairs):
    d={}
    for k,v in pairs:
        req(k not in d,"Duplicate JSON key");d[k]=v
    return d
def decode(x):return json.loads(x,object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(Refused("Nonfinite JSON")))
def verify_dir(root,pin=None):
    root=Path(root);req(root.is_dir() and not root.is_symlink() and safe_stat(root.lstat()),"Invalid extracted folder");root=root.resolve()
    found={};seen=set();found_dirs=set();total=0
    def traversal_failed(_):raise Refused("Directory traversal failed; use a readable clean extraction")
    for base,dirs,files in os.walk(root,followlinks=False,onerror=traversal_failed):
        for n in dirs+files:
            p=Path(base)/n;rel=safe_name(p.relative_to(root).as_posix());f=rel.casefold()
            req(f not in seen and len(seen)<MAX_FILES*4,"Case collision/path count");seen.add(f)
            m=p.lstat();req(safe_stat(m),"Unsafe file type or reparse point")
            if stat.S_ISREG(m.st_mode):
                req(m.st_nlink==1 and m.st_size<=MAX_FILE,"Hardlink/file cap")
                total+=m.st_size;req(total<=MAX_TOTAL,"Bundle size cap");found[rel]=p
            else:found_dirs.add(rel)
    req(len(found)<=MAX_FILES and MANIFEST in found,"Manifest missing/file cap")
    m=found[MANIFEST];req(m.stat().st_size<=131072,"Manifest size cap")
    got=file_hash(m)
    if pin is not None:req(ishash(pin) and pin==got,"Manifest pin mismatch")
    checks={};names=set()
    for line in m.read_text(encoding="utf-8").splitlines():
        h,sep,n=line.partition("  ");req(sep and ishash(h),"Bad digest line");safe_name(n)
        req(n.casefold() not in names and n!=MANIFEST,"Duplicate/self manifest entry");names.add(n.casefold());checks[n]=h
    req(set(found)-{MANIFEST}==set(checks),"Unexpected or missing files; use fresh extraction")
    expected_dirs={"/".join(n.split("/")[:i]) for n in checks for i in range(1,len(n.split("/")))}
    req(found_dirs==expected_dirs,"Unexpected or missing directories; use fresh extraction")
    req(REQUIRED_FILES<=set(checks),"Missing required runtime files")
    for n,h in checks.items():req(file_hash(found[n])==h,"Member hash mismatch: "+n)
    req(found["plugin.json"].stat().st_size<=200000 and found["mcp.json"].stat().st_size<=200000,"Metadata size cap")
    plugin=decode(found["plugin.json"].read_bytes());mcp=decode(found["mcp.json"].read_bytes())
    req(plugin.get("$schema")=="https://agent-plugins.org/schemas/1.0.0/plugin.schema.json" and plugin.get("name")=="pocket-to-infinity" and isinstance(plugin.get("version"),str) and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+",plugin["version"]),"Unexpected plugin manifest")
    req(mcp=={"$schema":"https://agent-plugins.org/schemas/1.0.0/mcp.schema.json","mcpServers":{"pocket-execution":MCP}},"Unexpected MCP command, args or adapters")
    return {"status":"INTEGRITY_VERIFIED","plugin_version":plugin["version"],"manifest_sha256":got,"external_manifest_pin":pin is not None,"verified_files":len(checks),"bundle_bytes":total,"mcp_manifest":mcp,"authenticity_proven":False,"host_installed":False}
def host_config(root,pin):
    req(ishash(pin),"Independent manifest pin required")
    verify_dir(root,pin);root=Path(root).resolve();python=Path(sys.executable).absolute() # preserve venv/symlink interpreter identity
    req(python.is_file() and sys.version_info>=(3,10),"Python 3.10+ required")
    return {"mcpServers":{"pocket-execution":{"command":str(python),"args":["-I","-B",str(root/"MCPLaunch.py")]}}}
# Bounded adaptive route verification, independent of the 1,000 target.
MAX_SMOKE_ROUTES=5000
def smoke_offsets(total):
    req(type(total) is int and 1<=total<=MAX_SMOKE_ROUTES,"Route count bound")
    return list(range(0,total,100))
def smoke_page(page,total,offset):
    req(isinstance(page,dict) and type(page.get("total")) is int and page["total"]==total and type(page.get("offset")) is int and page["offset"]==offset,"Route pagination mismatch")
    rows=page.get("routes")
    req(isinstance(rows,list) and len(rows)==min(100,total-offset),"Route page length mismatch")
    return rows
def smoke(root,pin):
    cfg=host_config(root,pin)["mcpServers"]["pocket-execution"]
    requests=[]
    def add(method,params):requests.append({"jsonrpc":"2.0","id":len(requests)+1,"method":method,"params":params})
    def call(name,args):add("tools/call",{"name":name,"arguments":args})
    add("initialize",{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"PortableVerify","version":"1"}});add("tools/list",{})
    env={k:os.environ[k] for k in ("PATH","SYSTEMROOT","WINDIR","TEMP","TMP","TMPDIR","LANG","LC_ALL") if k in os.environ}
    def run_batch(batch):
        p=subprocess.run([cfg["command"],*cfg["args"]],cwd=Path(root).resolve(),env=env,input="\n".join(map(json.dumps,batch))+"\n",capture_output=True,text=True,encoding="utf-8",timeout=25,check=True)
        req(len(p.stdout)<=8_000_000,"Smoke output cap");rr=[decode(x) for x in p.stdout.splitlines()]
        req(len(rr)==len(batch) and [r.get("id") for r in rr]==[r["id"] for r in batch],"Response identity mismatch")
        return rr
    call("pocket_execution_routes",{"offset":0,"limit":100})
    probe=run_batch(requests)
    req(probe[0]["result"]["protocolVersion"]=="2025-11-25","MCP initialize failed")
    first=decode(probe[2]["result"]["content"][0]["text"]);total=first["total"];offsets=smoke_offsets(total)
    smoke_page(first,total,0)
    # Repeat first page in the full fresh process; refusal on cross-process drift.
    for offset in offsets[1:]:call("pocket_execution_routes",{"offset":offset,"limit":100})
    page_end=2+len(offsets)
    for args in [
        {"route":"math.summary","arguments":{"values":[2,4,6]},"mode":"execute"},
        {"route":"math.sha256","arguments":{"text":"portable smoke"},"mode":"execute"},
        {"route":"github.repository","arguments":{"repo":"octocat/Hello-World"},"mode":"plan"},
        {"route":"github.push","arguments":{},"mode":"execute"},
        {"route":"math.summary","arguments":{},"mode":"execute"},
        {"steps":[{"id":"a","route":"math.returns","arguments":{"values":[2,4,8],"kind":"simple"}},{"id":"b","route":"math.summary","arguments":{"values":{"$ref":"a","path":"/returns"}}}],"mode":"execute"}]:call("pocket_execute",args)
    # Unicode round-trip exercises the portable host's UTF-8 wire contract.
    unicode_sample="München Ω 漢字 🐸"
    call("pocket_execute",{"route":"text.lines","arguments":{"text":unicode_sample,"start":1,"limit":1},"mode":"execute"})
    rr=run_batch(requests)
    req(rr[0]["result"]["protocolVersion"]=="2025-11-25","MCP initialize failed")
    req({"pocket_execution_routes","pocket_execute"}<={r["name"] for r in rr[1]["result"]["tools"]},"MCP tools missing")
    body=lambda i:decode(rr[i]["result"]["content"][0]["text"])
    routes=[];req(body(2)==first,"Route first page changed between smoke processes")
    for i,offset in enumerate(offsets,2):routes+=smoke_page(body(i),total,offset)
    req(len(routes)==total and len({r["route"] for r in routes})==total,"Route listing incomplete/duplicate")
    groups={}
    for r in routes:
        k=r["kind"];req(k in ("public_read","local_compute"),"Unknown route kind");groups[k]=groups.get(k,0)+1
    a,b,c,d,e,w=[body(i) for i in range(page_end,page_end+6)]
    req(a["status"]=="EXECUTED" and a["result"]["mean"]==4 and a["result_sha256"]==digest(a["result"]),"Math proof failed")
    req(b["status"]=="EXECUTED" and b["result"]["sha256"]==hashlib.sha256(b"portable smoke").hexdigest() and b["result_sha256"]==digest(b["result"]),"Hash proof failed")
    req(c["status"]=="READY_TO_TEST" and c["attempted"] is False,"External plan dispatched")
    req(d["status"]=="UNBOUND" and d["attempted"] is False and e["status"]=="REFUSED" and e["attempted"] is False,"Refusal proof failed")
    req(w["status"]=="WORKFLOW_EXECUTED" and len(w["steps"])==2 and w["result_sha256"]==digest(w["steps"]),"Workflow proof failed")
    u=body(page_end+6);req(u["status"]=="EXECUTED" and u["result"]["lines"]==[unicode_sample] and u["result_sha256"]==digest(u["result"]),"Unicode round-trip failed")
    verify_dir(root,pin)
    return {"smoke":"PASSED","runtime":sys.version.split()[0],"platform":sys.platform,"declared_routes":total,"verified_route_pages":len(offsets),"route_page_cap":MAX_SMOKE_ROUTES,"route_kinds":groups,"executed_local_samples":3,"unicode_wire_verified":True,"executed_local_workflows":1,"external_execution_verified":0,"external_plan_only":True,"unsafe_route_refused":True,"invalid_input_refused":True,"host_entitlements_verified":False}
def archive_snapshot(path):
    # Hash and parse the same bounded immutable bytes, not two path lookups.
    # O_NOFOLLOW/O_NONBLOCK are optional POSIX guards; fstat is also checked.
    path=Path(path);before=path.lstat()
    req(stat.S_ISREG(before.st_mode) and safe_stat(before) and before.st_size<=MAX_FILE,"Archive missing/unsafe/oversized")
    flags=os.O_RDONLY|getattr(os,"O_BINARY",0)|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0)
    fd=os.open(path,flags)
    try:
        opened=os.fstat(fd)
        req(stat.S_ISREG(opened.st_mode) and safe_stat(opened) and os.path.samestat(before,opened) and opened.st_size<=MAX_FILE,"Archive changed or unsafe before read")
        with os.fdopen(fd,"rb",closefd=False) as stream:snapshot=stream.read(MAX_FILE+1)
        after=os.fstat(fd)
        req(len(snapshot)<=MAX_FILE and len(snapshot)==opened.st_size==after.st_size and opened.st_mtime_ns==after.st_mtime_ns and opened.st_ctime_ns==after.st_ctime_ns,"Archive changed or oversized during read")
    finally:os.close(fd)
    return snapshot
def verify_archive(path,pin=None,smoke_test=False,desktop_test=False):
    snapshot=archive_snapshot(path)
    h=hashlib.sha256(snapshot).hexdigest()
    if pin is not None:req(ishash(pin) and pin==h,"Archive pin mismatch")
    if smoke_test or desktop_test:req(pin is not None,"Independent archive pin required")
    with tempfile.TemporaryDirectory(prefix="Pocket clean extraction ") as t:
        root=Path(t)/"Pocket (Ω) & Spaces";root.mkdir()
        with zipfile.ZipFile(io.BytesIO(snapshot)) as z:
            entries=preflight_entries(z.infolist())
            for i in entries:
                dest=root/i.filename;dest.parent.mkdir(parents=True,exist_ok=True);count=0
                with z.open(i) as src,dest.open("xb") as out:
                    while b:=src.read(65536):
                        count+=len(b);req(count<=i.file_size,"Archive size mismatch");out.write(b)
                req(count==i.file_size,"Archive size mismatch")
        out=verify_dir(root);out.update({"archive_sha256":h,"external_archive_pin":pin is not None})
        if smoke_test:out.update(smoke(root,out["manifest_sha256"]))
        if desktop_test:
            sys.path.insert(0,str(Path(__file__).resolve().parent))
            from DesktopSmoke import desktop_smoke
            out.update(desktop_smoke(root,out["manifest_sha256"]))
        return out
def main():
    sys.dont_write_bytecode=True
    p=argparse.ArgumentParser(description=__doc__);g=p.add_mutually_exclusive_group();g.add_argument("--archive");g.add_argument("--root")
    p.add_argument("--expected-archive-sha256");p.add_argument("--expected-manifest-sha256");p.add_argument("--smoke",action="store_true");p.add_argument("--host-config",action="store_true");p.add_argument("--desktop-smoke",action="store_true")
    a=p.parse_args()
    try:
        req(sys.version_info>=(3,10),"Python 3.10+ required")
        if a.archive:
            req(not a.host_config and not a.expected_manifest_sha256,"Archive cannot emit temporary-path host config")
            out=verify_archive(a.archive,a.expected_archive_sha256,a.smoke,a.desktop_smoke)
        else:
            req(not a.expected_archive_sha256,"Archive pin needs archive mode")
            root=a.root or Path(__file__).resolve().parent
            if a.host_config:
                req(not a.smoke and not a.desktop_smoke,"Host config and smoke are exclusive")
                out=host_config(root,a.expected_manifest_sha256)
            else:
                out=verify_dir(root,a.expected_manifest_sha256)
                if a.smoke:out.update(smoke(root,a.expected_manifest_sha256))
                if a.desktop_smoke:
                    sys.path.insert(0,str(Path(__file__).resolve().parent))
                    from DesktopSmoke import desktop_smoke
                    out.update(desktop_smoke(root,a.expected_manifest_sha256))
        print(json.dumps(out,indent=2,allow_nan=False));return 0
    except (Refused,ValueError,TypeError,AttributeError,KeyError,OSError,RuntimeError,zipfile.BadZipFile,subprocess.SubprocessError) as e:
        print(json.dumps({"status":"REFUSED","detail":str(e) if isinstance(e,Refused) else "Invalid or unavailable package"}));return 1
if __name__=="__main__":sys.exit(main())
