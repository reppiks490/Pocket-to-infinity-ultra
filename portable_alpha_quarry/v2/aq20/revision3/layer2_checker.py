"""Deterministic custody-only layered source capsule; never extracts or executes members."""
import hashlib,io,json,re,stat,sys,zipfile
BASE_HEAD="2c6fb86c9d20bc91b901e215bb23365ede4477e4"
BASE_SHA="6c340d3061ed865020b2845de278102d60dc3db97654957fd53bc516e97e5b0f"
BASE_SIZE=190715
IDS=["AQ%02d"%i for i in range(1,20)]
LIMIT=8*1024*1024
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,119}")
SHA=re.compile(r"[0-9a-f]{64}")
COMMIT=re.compile(r"[0-9a-f]{40}")
def digest(b):return hashlib.sha256(b).hexdigest()
def need(ok,label):
    if not ok:raise ValueError(label)
def unique(pairs):
    d={}
    for k,v in pairs:
        need(k not in d,"duplicate_json")
        d[k]=v
    return d
def parse(raw):
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:need(False,"constant"))
def safe(path):
    return all(NAME.fullmatch(x) and not x.endswith(".") and x.split(".")[0].upper() not in {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),*(f"LPT{i}" for i in range(1,10))} for x in path.split("/"))
def archive(raw,limit=LIMIT,count=50):
    need(type(raw) is bytes and len(raw)<=limit,"outer_size")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist(); names=[x.filename for x in infos]
        need(1<=len(names)<=count and len(set(n.casefold() for n in names))==len(names) and all(safe(n) for n in names),"unsafe_path")
        need(sum(x.file_size for x in infos)<=limit,"expanded_size")
        for x in infos:
            need(not x.is_dir() and stat.S_IFMT(x.external_attr>>16) in (0,stat.S_IFREG) and not x.flag_bits&1 and x.compress_type in (0,8),"unsafe_member")
        need(z.testzip() is None,"crc")
        return {x.filename:z.read(x) for x in infos}
def checksums(f):
    need("SHA256SUMS" in f,"missing_checksums")
    found={}
    for line in f["SHA256SUMS"].decode().splitlines():
        parts=line.split("  ",1)
        need(len(parts)==2 and SHA.fullmatch(parts[0]) and parts[1] not in found,"checksum_line")
        found[parts[1]]=parts[0]
    need(set(found)==set(f)-{"SHA256SUMS"},"incomplete_checksums")
    need(all(digest(f[k])==v for k,v in found.items()),"member_hash")
def pinned(raw,row):
    need(type(row.get("bytes")) is int and len(raw)==row["bytes"] and digest(raw)==row.get("sha256"),"nested_pin")
def register(paths,path):
    key=path.casefold()
    need(safe(path) and not any(key==p or key.startswith(p+"/") or p.startswith(key+"/") for p in paths),"logical_overwrite")
    paths.add(key)
def source_members(raw):
    f=archive(raw,2*1024*1024,32)
    need(all("/" not in k for k in f),"nonflat_source")
    checksums(f)
    need("MANIFEST.json" in f,"missing_manifest")
    return f
def verify_base(raw,paths):
    need(len(raw)==BASE_SIZE and digest(raw)==BASE_SHA,"base_pin")
    f=archive(raw);checksums(f)
    b=parse(f["BUNDLE_MANIFEST.json"])
    rows=b["packages"]
    need([r["mission"] for r in rows]==IDS and b["pending"]==[],"base_manifest")
    receipts=[];originals={}
    for r in rows:
        mid=r["mission"]; data=f[r["bundle_path"]];pinned(data,r)
        sf=source_members(data)
        m=parse(sf["MANIFEST.json"])
        need(m.get("mission")==mid+"-V2" and m.get("base")==r["base"],"base_identity")
        seen=set()
        for x in m.get("files",m.get("source_files")):
            k=x.get("path",x.get("name"));size=x.get("bytes",x.get("size_bytes",x.get("size")))
            need(k in sf and k not in seen and size==len(sf[k]) and digest(sf[k])==x.get("sha256"),"base_manifest_member")
            seen.add(k)
        need(seen==set(sf)-{"MANIFEST.json","SHA256SUMS"},"base_manifest_cover")
        for k in sf:register(paths,"portable_alpha_quarry/v2/"+mid.lower()+"/"+k)
        register(paths,r["path"]);originals[mid]=(r,data)
        receipts.append({"mission":mid,"members":len(sf),"sha256":digest(data)})
    return receipts,originals
def check(raw,expected):
    need(type(expected) is str and SHA.fullmatch(expected) and digest(raw)==expected,"outer_pin")
    f=archive(raw);checksums(f);m=parse(f["LAYER_MANIFEST.json"])
    need(m.get("format")=="alpha-quarry-v2-layer-2" and m.get("base")=={"head":BASE_HEAD,"sha256":BASE_SHA,"bytes":BASE_SIZE,"bundle_path":"base/AQ20-V2-source.zip"},"base_manifest_pin")
    need(type(m.get("as_of_utc")) is str and re.fullmatch(r"2026-12-31T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",m["as_of_utc"]),"as_of")
    rows=m["deltas"];pending=m["pending"]
    mids=[r["mission"] for r in rows]
    need(mids==sorted(set(mids)) and pending==sorted(set(pending)) and set(mids).isdisjoint(pending) and set(mids+pending)==set(IDS),"layer_coverage")
    required={"base/AQ20-V2-source.zip","LAYER_MANIFEST.json","layer_checker.py","test_layer.py","README.md","HANDOFF.md","SHA256SUMS"}|{"deltas/"+mid+".zip" for mid in mids}
    need(set(f)==required,"layer_members")
    paths=set();base,orig=verify_base(f["base/AQ20-V2-source.zip"],paths);out=[]
    for r in rows:
        mid=r["mission"];base_row,base_raw=orig[mid]
        need(r.get("pr")==base_row["pr"] and r.get("base_head")==base_row["head"] and type(r.get("head")) is str and COMMIT.fullmatch(r["head"]) and r["head"]!=r["base_head"],"delta_identity")
        p=r["path"]; prefix="portable_alpha_quarry/v2/"+mid.lower()+"/"
        need(type(p) is str and p.startswith(prefix) and p.endswith(".zip") and len(p.split("/"))==5 and safe(p) and r.get("bundle_path")=="deltas/"+mid+".zip","delta_path")
        need(type(r.get("prior_test_report")) is str and bool(r["prior_test_report"]),"prior_test_report")
        data=f[r["bundle_path"]];pinned(data,r);sf=source_members(data)
        dm=parse(sf["MANIFEST.json"])
        need(type(dm.get("mission")) is str and dm["mission"].startswith(mid+"-V2") and dm.get("parent",dm.get("base_head"))==r["base_head"],"delta_manifest_identity")
        rows2=dm.get("files",dm.get("source_files"))
        if type(rows2) is dict:rows2=[{"path":k,**v} for k,v in rows2.items()]
        need(type(rows2) is list,"delta_manifest_shape")
        seen=set()
        for entry in rows2:
            name=entry.get("path",entry.get("name"));size=entry.get("bytes",entry.get("size_bytes",entry.get("size")))
            need(name in sf and name not in seen and type(size) is int and size==len(sf[name]) and entry.get("sha256")==digest(sf[name]),"delta_manifest_member")
            seen.add(name)
        need(seen==set(sf)-{"MANIFEST.json","SHA256SUMS"},"delta_manifest_cover")
        # A delta is an independently versioned package in a new subdirectory, never an overlay.
        folder=p.rsplit("/",1)[0]+"/"
        register(paths,p)
        for k in sf:register(paths,folder+k)
        # Any explicitly embedded original ZIP must equal the original custody byte sequence.
        for k,v in sf.items():
            if k.endswith(".zip"):
                match=[o[0]["mission"] for o in orig.values() if o[1]==v]
                need(bool(match),"embedded_zip_not_original")
        out.append({"mission":mid,"members":len(sf),"sha256":digest(data),"bytes":len(data)})
    return {"status":"custody_verified","base_packages":base,"deltas":out,"pending":pending,"logical_paths":len(paths),"runtime_claim":"none; no extraction or dispatch"}
def deterministic(files):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        for k,v in sorted(files.items()):
            info=zipfile.ZipInfo(k,(2026,12,31,0,0,0));info.compress_type=0;info.create_system=3;info.external_attr=0o100644<<16;z.writestr(info,v)
    return b.getvalue()
def build(files):
    need("SHA256SUMS" not in files,"duplicate_checksums")
    f=dict(files);f["SHA256SUMS"]="".join(digest(f[k])+"  "+k+"\n" for k in sorted(f)).encode()
    return deterministic(f)
def main():
    try:
        need(len(sys.argv)==3,"usage")
        if sys.argv[1]=="-":raw=sys.stdin.buffer.read(LIMIT+1)
        else:
            with open(sys.argv[1],"rb") as f:raw=f.read(LIMIT+1)
        print(json.dumps(check(raw,sys.argv[2]),sort_keys=True));return 0
    except (ValueError,TypeError,KeyError,UnicodeError,OverflowError,OSError,zipfile.BadZipFile,RuntimeError,RecursionError):
        print('{"error":"invalid_layer"}');return 2
if __name__=="__main__":sys.exit(main())
