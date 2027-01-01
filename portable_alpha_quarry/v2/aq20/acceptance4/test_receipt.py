import io,json,pathlib,sys,zipfile,hashlib,subprocess,unittest
if "SOURCE" not in globals():SOURCE=pathlib.Path(__file__).with_name("check_receipt.py").read_text()
if "PACKAGE" not in globals():PACKAGE=pathlib.Path(sys.argv.pop(1)).read_bytes()
def h(b):return hashlib.sha256(b).hexdigest()
def run(b,d=None):
    p=subprocess.run([sys.executable,"-I","-B","-c",SOURCE,d or h(b)],input=b,capture_output=True,timeout=10)
    return p.returncode,json.loads(p.stdout)
def unpack(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:return {k:z.read(k) for k in z.namelist()}
def repack(f,fix_manifest=True):
    f=dict(f);f.pop("SHA256SUMS",None)
    if fix_manifest:
        m=json.loads(f["MANIFEST.json"]);m["files"]=[{"path":k,"bytes":len(v),"sha256":h(v)} for k,v in sorted(f.items()) if k!="MANIFEST.json"];f["MANIFEST.json"]=json.dumps(m).encode()
    f["SHA256SUMS"]="".join(h(v)+"  "+k+"\n" for k,v in sorted(f.items())).encode()
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        for k,v in sorted(f.items()):z.writestr(k,v)
    return b.getvalue()
def mutate(name,fn):
    f=unpack(PACKAGE);x=json.loads(f[name]);fn(x);f[name]=json.dumps(x).encode();return repack(f)
class Tests(unittest.TestCase):
    def reject(self,b,d=None):self.assertEqual(run(b,d),(2,{"error":"invalid_receipt"}))
    def test_actual(self):
        rc,o=run(PACKAGE);self.assertEqual(rc,0);self.assertEqual(o["status"],"receipt_consistent");self.assertEqual(o["prior_source_pins"],54);self.assertEqual(o["preflight_additions"],636);self.assertFalse(o["runtime_replayed"]);self.assertEqual(o["accepted"]+len(o["pending"]),19)
    def test_outer_hash(self):self.reject(PACKAGE,"0"*64)
    def test_note_tamper(self):
        f=unpack(PACKAGE);f["evidence/AQ01.md"]+=b"x";self.reject(repack(f))
    def test_count_inflation(self):
        self.reject(mutate("INDEX.json",lambda x:x.update({"reported_cli_invocations_sum":x["reported_cli_invocations_sum"]+1})))
    def test_prior_blocked(self):
        self.reject(mutate("INDEX.json",lambda x:x.update({"prior_third_pending":[]})))
        self.reject(mutate("PINS.json",lambda x:x.append(dict(x[-1]))))
    def test_path_preflight(self):
        self.reject(mutate("PREFLIGHT.json",lambda x:x.update({"distinct":635})))
    def test_unexpected_path(self):
        f=unpack(PACKAGE);f["unknown.txt"]=b"x";self.reject(repack(f))
    def test_parent_pin(self):
        def change(x):next(r for r in x if r["layer"]==2)["parent"]="0"*40
        self.reject(mutate("PINS.json",change))
if __name__=="__main__":unittest.main()
