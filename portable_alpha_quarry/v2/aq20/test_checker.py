import hashlib,io,json,pathlib,subprocess,sys,unittest,zipfile
if "CHECKER" not in globals():CHECKER=pathlib.Path(__file__).with_name("checker.py").read_text()
ns={"__name__":"checker_test"};exec(compile(CHECKER,"checker.py","exec"),ns)
def sha(b):return hashlib.sha256(b).hexdigest()
def zpack(files):
    return ns["deterministic_zip"](files)
def synthetic(mid):
    file=b"synthetic source bytes (not executable)"
    m=json.dumps({"mission":mid+"-V2","base":"a"*40,"files":[{"path":"fixture.txt","bytes":len(file),"sha256":sha(file)}]}).encode()
    f={"fixture.txt":file,"MANIFEST.json":m};f["SHA256SUMS"]=ns["sumfile"](f);return zpack(f)
def make():
    entries=[];f={k:b"synthetic" for k in ns["EXTRAS"]}
    for idx,mid in enumerate(ns["IDS"]):
        p=ns["package_name"](mid);b=synthetic(mid);f[p]=b
        entries.append({"mission":mid,"pr":idx+1,"head":"b"*40,"base":"a"*40,"path":"portable_alpha_quarry/v2/"+mid.lower()+"/"+mid+"-V2-source.zip","bundle_path":p,"bytes":len(b),"sha256":sha(b),"prior_test_report":"synthetic test","limitations":"synthetic"})
    f["BUNDLE_MANIFEST.json"]=json.dumps({"format":"alpha-quarry-v2-candidate-1","pending":[],"packages":entries}).encode()
    return f
def outer(f):
    f=dict(f);f["SHA256SUMS"]=ns["sumfile"](f);return zpack(f)
def cli(b,pin=None):
    p=subprocess.run([sys.executable,"-I","-B","-c",CHECKER,"-",pin or sha(b)],input=b,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10);return p.returncode,json.loads(p.stdout)
class Tests(unittest.TestCase):
    def test_complete_deterministic(self):
        f=make();a=ns["build"](f);b=ns["build"](dict(reversed(list(f.items()))));self.assertEqual(a,b)
        code,r=cli(a);self.assertEqual(code,0);self.assertEqual(len(r["packages"]),19);self.assertEqual(r["runtime_claim"],"none from custody verification")
    def test_wrong_outer(self):
        self.assertEqual(cli(outer(make()),"0"*64),(2,{"error":"invalid_bundle"}))
    def test_incomplete_manifest(self):
        f=make();m=json.loads(f["BUNDLE_MANIFEST.json"]);m["packages"].pop();f["BUNDLE_MANIFEST.json"]=json.dumps(m).encode()
        self.assertEqual(cli(outer(f))[0],2)
    def test_missing_package(self):
        f=make();f.pop(ns["package_name"]("AQ02"));self.assertEqual(cli(outer(f))[0],2)
    def test_wrong_nested_hash(self):
        f=make();m=json.loads(f["BUNDLE_MANIFEST.json"]);m["packages"][0]["sha256"]="0"*64;f["BUNDLE_MANIFEST.json"]=json.dumps(m).encode();self.assertEqual(cli(outer(f))[0],2)
    def test_inner_incomplete_manifest_and_checksum(self):
        for mode in ("manifest","checksum","unsafe_path"):
            f=make();p=ns["package_name"]("AQ01");b=f[p];z=zipfile.ZipFile(io.BytesIO(b));inner={k:z.read(k) for k in z.namelist()}
            if mode=="manifest":
                m=json.loads(inner["MANIFEST.json"]);m["files"]=[];inner["MANIFEST.json"]=json.dumps(m).encode();inner["SHA256SUMS"]=ns["sumfile"](inner)
            elif mode=="checksum":inner["SHA256SUMS"]=b""
            else:inner["../escape"]=b"bad";inner["SHA256SUMS"]=ns["sumfile"](inner)
            new=zpack(inner);f[p]=new;m=json.loads(f["BUNDLE_MANIFEST.json"]);m["packages"][0].update(bytes=len(new),sha256=sha(new));f["BUNDLE_MANIFEST.json"]=json.dumps(m).encode()
            self.assertEqual(cli(outer(f))[0],2)
if __name__=="__main__":unittest.main()
