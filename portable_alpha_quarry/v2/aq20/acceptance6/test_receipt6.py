import io,json,pathlib,sys,zipfile,hashlib,subprocess,unittest
if "SOURCE" not in globals():SOURCE=pathlib.Path(__file__).with_name("check_receipt6.py").read_text()
if "PACKAGE" not in globals():PACKAGE=pathlib.Path(sys.argv.pop(1)).read_bytes()
def h(b):return hashlib.sha256(b).hexdigest()
def run(b,d=None):
    p=subprocess.run([sys.executable,"-I","-B","-c",SOURCE,d or h(b)],input=b,capture_output=True,timeout=10)
    return p.returncode,json.loads(p.stdout)
def unpack(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:return {k:z.read(k) for k in z.namelist()}
def pack(f):
    f=dict(f);f.pop("SHA256SUMS",None)
    m=json.loads(f["MANIFEST.json"]);m["files"]=[{"path":k,"bytes":len(v),"sha256":h(v)} for k,v in sorted(f.items()) if k!="MANIFEST.json"];f["MANIFEST.json"]=json.dumps(m).encode()
    f["SHA256SUMS"]="".join(h(v)+"  "+k+"\n" for k,v in sorted(f.items())).encode()
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        for k,v in sorted(f.items()):z.writestr(k,v)
    return b.getvalue()
def mutate(name,fn):
    f=unpack(PACKAGE);x=json.loads(f[name]);fn(x);f[name]=json.dumps(x).encode();return pack(f)
class Test(unittest.TestCase):
    def reject(self,b,d=None):self.assertEqual(run(b,d),(2,{"error":"invalid_receipt"}))
    def test_actual(self):
        rc,o=run(PACKAGE);self.assertEqual(rc,0);self.assertEqual(o["prior_source_pins"],60);self.assertEqual(o["prior_logical_paths"],616);self.assertEqual(o["observations"],6);self.assertEqual(o["reported_cli_invocations_sum"],52);self.assertFalse(o["runtime_replayed"]);self.assertEqual(len(o["covered_missions"]),7)
    def test_outer(self):self.reject(PACKAGE,"0"*64)
    def test_note_tamper(self):
        f=unpack(PACKAGE);f["evidence/AQ05.md"]+=b"x";self.reject(pack(f))
    def test_double_count(self):
        self.reject(mutate("INDEX.json",lambda x:x.update({"reported_cli_invocations_sum":53})))
        self.reject(mutate("INDEX.json",lambda x:x["observations"][-1]["covers"].append("AQ16")))
    def test_prior_pins(self):
        self.reject(mutate("INDEX.json",lambda x:x["revision4"].update({"source_packages":61})))
        self.reject(mutate("INDEX.json",lambda x:x.update({"prior_third_pending":[]})))
    def test_preflight(self):self.reject(mutate("PREFLIGHT.json",lambda x:x.update({"count":752})))
    def test_pin_chain(self):
        def ch(x):next(r for r in x if r["layer"]==4)["parent"]="0"*40
        self.reject(mutate("PINS.json",ch))
    def test_unknown_path(self):
        f=unpack(PACKAGE);f["unknown.txt"]=b"x";self.reject(pack(f))
if __name__=="__main__":unittest.main()
