import json,hashlib,io,pathlib,sys,zipfile,unittest,subprocess
if "SOURCE" not in globals():
    p=pathlib.Path(__file__).parent;SOURCE=(p/"layer3_checker.py").read_text();PIN=(p/"layer2_checker.py").read_text()
if "LAYER" not in globals():LAYER=pathlib.Path(sys.argv.pop(1)).read_bytes()
def h(b):return hashlib.sha256(b).hexdigest()
def cli(b,sha=None,pin=PIN):
    r=subprocess.run([sys.executable,"-I","-B","-c","PIN="+repr(pin)+"\n"+SOURCE,"-",sha or h(b)],input=b,capture_output=True,timeout=20)
    return r.returncode,json.loads(r.stdout)
def unpack(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:return {k:z.read(k) for k in z.namelist()}
def pack(f):
    f=dict(f);f.pop("SHA256SUMS",None);f["SHA256SUMS"]="".join(h(v)+"  "+k+"\n" for k,v in sorted(f.items())).encode()
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        for k,v in sorted(f.items()):z.writestr(k,v)
    return b.getvalue()
def modify(fn):
    f=unpack(LAYER);m=json.loads(f["LAYER_MANIFEST.json"]);fn(m,f);f["LAYER_MANIFEST.json"]=json.dumps(m).encode();return pack(f)
class Test(unittest.TestCase):
    def reject(self,b,sha=None,pin=PIN):self.assertEqual(cli(b,sha,pin),(2,{"error":"invalid_layer"}))
    def test_actual(self):
        rc,o=cli(LAYER);self.assertEqual(rc,0);self.assertEqual(len(o["original_packages"]),19);self.assertEqual(len(o["revision2_packages"]),19)
        self.assertEqual(len(o["third_packages"])+len(o["pending"]),19);self.assertTrue({"AQ07","AQ14","AQ19"}<={x["mission"] for x in o["pending"]});self.assertEqual(o["status"],"custody_verified")
    def test_outer_and_prior_hash(self):
        self.reject(LAYER,"0"*64)
        self.reject(modify(lambda m,f:f.update({m["revision2"]["bundle_path"]:f[m["revision2"]["bundle_path"]]+b"x"})))
        self.reject(modify(lambda m,f:m["original"].update({"sha256":"0"*64})))
    def test_dependency_pin(self):
        self.reject(LAYER,pin=PIN+"\n# tamper")
        self.reject(modify(lambda m,f:f.update({"layer2_checker.py":f["layer2_checker.py"]+b"x"})))
    def test_missing(self):
        self.reject(modify(lambda m,f:f.pop(m["deltas"][0]["bundle_path"])))
        self.reject(modify(lambda m,f:m["deltas"].pop(0)))
    def test_overwrite(self):
        def mutation(m,f):
            row=m["deltas"][0]
            row["path"]="portable_alpha_quarry/v2/aq01/interoperability/AQ01-V2-interop-source.zip"
        self.reject(modify(mutation))
        self.reject(modify(lambda m,f:m["deltas"].append(dict(m["deltas"][0]))))
    def test_parent_and_tamper(self):
        self.reject(modify(lambda m,f:m["deltas"][0].update({"parent":"0"*40})))
        self.reject(modify(lambda m,f:f.update({m["deltas"][0]["bundle_path"]:f[m["deltas"][0]["bundle_path"]]+b"x"})))
    def test_pending(self):
        def mutation(m,f):
            row=m["deltas"].pop();m["pending"]=sorted(m["pending"]+[{"mission":row["mission"],"reason":"not_verified_at_snapshot"}],key=lambda x:x["mission"]);f.pop(row["bundle_path"])
        rc,o=cli(modify(mutation));self.assertEqual(rc,0);self.assertEqual(len(o["third_packages"])+len(o["pending"]),19)
        self.reject(modify(lambda m,f:m["pending"][0].update({"reason":"not_verified_at_snapshot"})))
    def test_unsafe(self):self.reject(modify(lambda m,f:f.update({"../bad":b"x"})))
    def test_nested_manifest(self):
        def mutation(m,f):
            r=m["deltas"][0];sub=unpack(f[r["bundle_path"]]);sm=json.loads(sub["MANIFEST.json"]);sm["parent"]="0"*40;sub["MANIFEST.json"]=json.dumps(sm).encode()
            changed=pack(sub);f[r["bundle_path"]]=changed;r["bytes"]=len(changed);r["sha256"]=h(changed)
        self.reject(modify(mutation))
if __name__=="__main__":unittest.main()
