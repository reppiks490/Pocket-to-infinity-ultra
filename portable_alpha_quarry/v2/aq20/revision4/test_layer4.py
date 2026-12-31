import io,json,pathlib,sys,zipfile,hashlib,subprocess,unittest
if "SOURCE" not in globals():
    p=pathlib.Path(__file__).parent;SOURCE=(p/"layer4_checker.py").read_text();DEPS={k:(p/k).read_text() for k in ("layer2_checker.py","layer3_checker.py","check_receipt.py")}
if "LAYER" not in globals():LAYER=pathlib.Path(sys.argv.pop(1)).read_bytes()
def h(b):return hashlib.sha256(b).hexdigest()
def cli(b,d=None,deps=DEPS):
    r=subprocess.run([sys.executable,"-I","-B","-c","DEPS="+repr(deps)+"\n"+SOURCE,"-",d or h(b)],input=b,capture_output=True,timeout=30)
    return r.returncode,json.loads(r.stdout)
def unpack(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:return {k:z.read(k) for k in z.namelist()}
def pack(f):
    f=dict(f);f.pop("SHA256SUMS",None);f["SHA256SUMS"]="".join(h(v)+"  "+k+"\n" for k,v in sorted(f.items())).encode()
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        for k,v in sorted(f.items()):z.writestr(k,v)
    return b.getvalue()
def mutate(fn):
    f=unpack(LAYER);m=json.loads(f["LAYER_MANIFEST.json"]);fn(m,f);f["LAYER_MANIFEST.json"]=json.dumps(m).encode();return pack(f)
class Test(unittest.TestCase):
    def reject(self,b,d=None,deps=DEPS):self.assertEqual(cli(b,d,deps),(2,{"error":"invalid_layer"}))
    def test_actual(self):
        rc,o=cli(LAYER);self.assertEqual(rc,0);self.assertEqual(o["previous_source_packages"],54);self.assertEqual(o["total_source_packages"],54+len(o["new_source_packages"]));self.assertEqual(o["acceptance_receipts"],1);self.assertEqual(o["accepted_prior_stacks"],19)
        self.assertEqual(len(o["new_source_packages"])+len(o["unchanged"])+len(o["review_in_progress"]),19)
    def test_outer(self):self.reject(LAYER,"0"*64)
    def test_prior(self):
        for k in ("revision3","acceptance4"):
            self.reject(mutate(lambda m,f:f.update({m[k]["bundle_path"]:f[m[k]["bundle_path"]]+b"x"})))
    def test_checker_pin(self):
        deps=dict(DEPS);deps["check_receipt.py"]+="\n# tamper";self.reject(LAYER,deps=deps)
        self.reject(mutate(lambda m,f:f.update({"layer3_checker.py":f["layer3_checker.py"]+b"x"})))
    def test_missing_duplicate(self):
        self.reject(mutate(lambda m,f:f.pop(m["deltas"][0]["bundle_path"])))
        self.reject(mutate(lambda m,f:m["deltas"].append(dict(m["deltas"][0]))))
    def test_overwrite(self):
        def fn(m,f):m["deltas"][0]["path"]="portable_alpha_quarry/v2/aq04/duration_weighted/AQ04-DURATION-source.zip"
        self.reject(mutate(fn))
    def test_delta_pin(self):
        self.reject(mutate(lambda m,f:m["deltas"][0].update({"parent":"0"*40})))
        self.reject(mutate(lambda m,f:f.update({m["deltas"][0]["bundle_path"]:f[m["deltas"][0]["bundle_path"]]+b"x"})))
    def test_disposition(self):
        self.reject(mutate(lambda m,f:next(x for x in m["dispositions"] if x["mission"]=="AQ07").update({"status":"review_in_progress"})))
        self.reject(mutate(lambda m,f:m.update({"prior_third_pending":[]})))
    def test_path(self):self.reject(mutate(lambda m,f:f.update({"../outside":b"x"})))
if __name__=="__main__":unittest.main()
