"""Bounded deterministic Alpha-Quarry V2 candidate custody bundle, not an executor."""
import hashlib,io,json,re,stat,sys,zipfile
IDS=tuple("AQ%02d"%i for i in range(1,20))
PENDING=[]
LIMIT=4*1024*1024
ITEM_LIMIT=2*1024*1024
SHA=re.compile("[0-9a-f]{64}")
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,119}")
EXTRAS={"checker.py","replay_pinned.py","test_checker.py","README.md","BUNDLE_MANIFEST.json","REPLAY_RECEIPT.json"}
def digest(b):return hashlib.sha256(b).hexdigest()
def require(ok,label):
    if not ok:raise ValueError(label)
def unique(pairs):
    d={}
    for k,v in pairs:
        require(k not in d,"duplicate_json_key")
        d[k]=v
    return d
def parse(b):
    return json.loads(b.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:require(False,"nonfinite"))
def archive(b,allowed,max_count=40,limit=LIMIT):
    require(type(b) is bytes and len(b)<=limit,"archive_limit")
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        info=z.infolist();names=[x.filename for x in info]
        require(1<=len(info)<=max_count and len(names)==len(set(names)),"member_count_or_duplicate")
        require(all(allowed(x) for x in names),"unsafe_or_unexpected_path")
        require(sum(x.file_size for x in info)<=limit,"expanded_size_limit")
        for x in info:
            require(not x.is_dir() and stat.S_IFMT(x.external_attr>>16) in (0,stat.S_IFREG) and not (x.flag_bits&1) and x.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED),"unsafe_member")
        require(z.testzip() is None,"crc")
        return {x.filename:z.read(x) for x in info}
def sumfile(files):
    return "".join(digest(files[k])+"  "+k+"\n" for k in sorted(files) if k!="SHA256SUMS").encode()
def checksums(files):
    require("SHA256SUMS" in files,"missing_checksums")
    lines=files["SHA256SUMS"].decode("utf-8").splitlines()
    found={}
    for line in lines:
        pair=line.split("  ",1)
        require(len(pair)==2 and SHA.fullmatch(pair[0]) and pair[1] not in found,"checksum_line")
        found[pair[1]]=pair[0]
    require(set(found)==set(files)-{"SHA256SUMS"},"incomplete_checksums")
    require(all(digest(files[k])==v for k,v in found.items()),"member_hash")
def package_name(mid):return "packages/"+mid+"-V2-source.zip"
def inner(data,entry):
    require(len(data)==entry["bytes"] and digest(data)==entry["sha256"],"nested_pin")
    files=archive(data,lambda x:NAME.fullmatch(x),32,ITEM_LIMIT);checksums(files)
    require("MANIFEST.json" in files,"inner_manifest")
    m=parse(files["MANIFEST.json"])
    require(type(m) is dict and m.get("mission")==entry["mission"]+"-V2" and m.get("base")==entry["base"],"inner_identity")
    rows=m.get("files",m.get("source_files"))
    require(type(rows) is list,"inner_manifest_files")
    paths=set()
    for r in rows:
        require(type(r) is dict,"inner_file")
        name=r.get("path",r.get("name"))
        size=r.get("bytes",r.get("size_bytes",r.get("size")))
        require(type(name) is str and name not in paths and name in files and type(size) is int and len(files[name])==size and r.get("sha256")==digest(files[name]),"inner_manifest_pin")
        paths.add(name)
    require(paths==set(files)-{"MANIFEST.json","SHA256SUMS"},"inner_manifest_incomplete")
    return {"mission":entry["mission"],"members":len(files),"sha256":digest(data),"bytes":len(data)}
def check(data,expected_sha):
    require(type(expected_sha) is str and SHA.fullmatch(expected_sha) and digest(data)==expected_sha,"outer_pin")
    required=EXTRAS|{"SHA256SUMS"}|{package_name(mid) for mid in IDS}
    f=archive(data,lambda x:x in required)
    require(set(f)==required,"outer_incomplete")
    checksums(f)
    m=parse(f["BUNDLE_MANIFEST.json"])
    require(type(m) is dict and m.get("format")=="alpha-quarry-v2-candidate-1" and m.get("pending")==PENDING and type(m.get("packages")) is list,"manifest_shape")
    rows=m["packages"]
    require(all(type(r) is dict and "mission" in r for r in rows),"manifest_entry")
    require([r["mission"] for r in rows]==list(IDS),"manifest_incomplete_or_order")
    receipts=[]
    for e in rows:
        mid=e["mission"]
        require(type(e.get("pr")) is int and e["pr"]>0 and type(e.get("head")) is str and re.fullmatch("[0-9a-f]{40}",e["head"]) and type(e.get("base")) is str and re.fullmatch("[0-9a-f]{40}",e["base"]),"source_pin")
        require(e.get("path")=="portable_alpha_quarry/v2/"+mid.lower()+"/"+mid+"-V2-source.zip" and e.get("bundle_path")==package_name(mid),"package_path")
        require(type(e.get("bytes")) is int and 0<e["bytes"]<=ITEM_LIMIT and type(e.get("sha256")) is str and SHA.fullmatch(e["sha256"]),"package_pin")
        require(type(e.get("prior_test_report")) is str and bool(e["prior_test_report"]) and type(e.get("limitations")) is str and bool(e["limitations"]),"evidence_fields")
        receipts.append(inner(f[package_name(mid)],e))
    return {"status":"custody_verified","outer_sha256":digest(data),"packages":receipts,"pending":PENDING,"runtime_claim":"none from custody verification"}
def deterministic_zip(files):
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w",compression=zipfile.ZIP_STORED) as z:
        for path in sorted(files):
            info=zipfile.ZipInfo(path,(2026,12,31,0,0,0));info.compress_type=zipfile.ZIP_STORED;info.create_system=3;info.external_attr=0o100644<<16
            z.writestr(info,files[path])
    return b.getvalue()
def build(files):
    require("SHA256SUMS" not in files,"explicit_checksums_not_allowed")
    f=dict(files);f["SHA256SUMS"]=sumfile(f)
    raw=deterministic_zip(f);check(raw,digest(raw));return raw
def main():
    try:
        require(len(sys.argv)==3,"usage")
        if sys.argv[1]=="-":data=sys.stdin.buffer.read(LIMIT+1)
        else:
            with open(sys.argv[1],"rb") as f:data=f.read(LIMIT+1)
        print(json.dumps(check(data,sys.argv[2]),sort_keys=True));return 0
    except (ValueError,TypeError,UnicodeError,KeyError,OverflowError,OSError,zipfile.BadZipFile,RuntimeError):
        print('{"error":"invalid_bundle"}');return 2
if __name__=="__main__":sys.exit(main())
