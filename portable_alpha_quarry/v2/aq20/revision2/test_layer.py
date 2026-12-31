import json,hashlib,io,pathlib,sys,zipfile,unittest,subprocess
if "SOURCE" not in globals():SOURCE=pathlib.Path(__file__).with_name("layer_checker.py").read_text()
if "LAYER" not in globals():
    LAYER=pathlib.Path(sys.argv.pop(1)).read_bytes()
def h(b):return hashlib.sha256(b).hexdigest()
def cli(b,sha=None):
    r=subprocess.run([sys.executable,"-I","-B","-c",SOURCE,"-",sha or h(b)],input=b,capture_output=True,timeout=20)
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
    def reject(self,b,sha=None):self.assertEqual(cli(b,sha),(2,{"error":"invalid_layer"}))
    def test_actual(self):
        rc,o=cli(LAYER);self.assertEqual(rc,0);self.assertEqual(len(o["base_packages"]),19);self.assertEqual(len(o["deltas"])+len(o["pending"]),19)
        self.assertEqual(o["status"],"custody_verified");self.assertEqual(o["runtime_claim"],"none; no extraction or dispatch")
    def test_outer_hash(self):self.reject(LAYER,"0"*64)
    def test_base_pin(self):
        def mutation(m,f):f["base/AQ20-V2-source.zip"]+=b"x"
        self.reject(modify(mutation))
    def test_missing(self):
        def mutation(m,f):f.pop(m["deltas"][0]["bundle_path"])
        self.reject(modify(mutation))
        self.reject(modify(lambda m,f:m["deltas"].pop(0)))
    def test_delta_pin(self):
        def mutation(m,f):f[m["deltas"][0]["bundle_path"]]+=b"x"
        self.reject(modify(mutation))
    def test_conflict(self):
        def mutation(m,f):
            # Attempt to place an additive archive directly over the base source path.
            m["deltas"][0]["path"]="portable_alpha_quarry/v2/aq01/AQ01-V2-source.zip"
        self.reject(modify(mutation))
        def duplicate(m,f):m["deltas"].append(dict(m["deltas"][0]))
        self.reject(modify(duplicate))
    def test_traversal(self):
        self.reject(modify(lambda m,f:f.update({"../outside":b"x"})))
    def test_additive_pending(self):
        def mutation(m,f):
            r=m["deltas"].pop();m["pending"]=sorted(m["pending"]+[r["mission"]]);f.pop(r["bundle_path"])
        rc,o=cli(modify(mutation));self.assertEqual(rc,0);self.assertEqual(len(o["deltas"])+len(o["pending"]),19)
    def test_embedded_tamper(self):
        def mutation(m,f):
            r=m["deltas"][0];sub=unpack(f[r["bundle_path"]]);sub["foreign.zip"]=b"not-authorized-original"
            sm=json.loads(sub["MANIFEST.json"]);sm["files"].append({"path":"foreign.zip","bytes":len(sub["foreign.zip"]),"sha256":h(sub["foreign.zip"])});sub["MANIFEST.json"]=json.dumps(sm).encode()
            changed=pack(sub);f[r["bundle_path"]]=changed;r["bytes"]=len(changed);r["sha256"]=h(changed)
        self.reject(modify(mutation))
if __name__=="__main__":unittest.main()
