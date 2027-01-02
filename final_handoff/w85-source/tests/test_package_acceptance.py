"""Small synthetic ZIP controls, prior reviewed assembler compared as data."""
import hashlib,io,json,pathlib,sys,tempfile,unittest,zipfile,stat
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import verify_recipient_package as v
import prior_assemble

def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def fixture():
    spec={"schema":"pocket.integration.overlay/1","base_commit":"a"*40,
          "base_files":[{"path":"base.py","git_blob":blob(b"base")}],
          "overlay_paths":["source.py"],"overlay_git_blobs":{"source.py":blob(b"original")},
          "evidence_paths":["evidence/test.json"]}
    return {"README.md":b"fixture","SPEC.json":json.dumps(spec).encode(),"assemble.py":b"# inert",
            "overlay/source.py":b"original","evidence/test.json":b"{}"}
def pack(files,extra=None):
    data=dict(files)
    data["SHA256SUMS"]=b"".join(sha(value).encode()+b"  "+name.encode()+b"\n" for name,value in sorted(files.items()))
    b=io.BytesIO()
    with zipfile.ZipFile(b,"w") as z:
        for path,value in data.items():z.writestr(path,value)
        if extra:extra(z)
    return b.getvalue(),data

class Acceptance(unittest.TestCase):
    def checked(self,files):
        b,_=pack(files)
        return v.verify_package(b,sha(b))
    def test_good_package_and_legacy_pin_scope(self):
        f=fixture();r=self.checked(f)
        self.assertEqual(r["status"],"PIN_CLOSURE_VERIFIED")
        self.assertEqual(r["overlay_pins_verified"],1)
        self.assertFalse(r["execution_authorized"])
        spec=json.loads(f["SPEC.json"]);del spec["overlay_git_blobs"];f["SPEC.json"]=json.dumps(spec).encode()
        self.assertEqual(self.checked(f)["status"],"REVIEW_REQUIRED_LEGACY_PINS")
    def test_mutated_overlay_with_recomputed_checksum_old_assembler_accepts_strict_refuses(self):
        f=fixture();f["overlay/source.py"]=b"changed"
        b,data=pack(f)
        with tempfile.TemporaryDirectory() as tmp:
            root=pathlib.Path(tmp);pkg=root/"package";base=root/"base"
            pkg.mkdir();base.mkdir();(base/"base.py").write_bytes(b"base")
            for name,content in data.items():
                p=pkg/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(content)
            with patch.object(prior_assemble,"HERE",pkg):
                old=prior_assemble.assemble(base,root/"old-output")
            self.assertEqual(old["status"],"ASSEMBLED_REVIEW_ONLY")
            self.assertEqual((root/"old-output"/"source.py").read_bytes(),b"changed")
        with self.assertRaises(v.AcceptanceRefusal):v.verify_package(b,sha(b))
    def test_extra_file_even_with_recomputed_manifest_refuses(self):
        f=fixture();f["unexpected.txt"]=b"extra"
        with self.assertRaises(v.AcceptanceRefusal):self.checked(f)
    def test_bad_external_digest_refuses(self):
        b,_=pack(fixture())
        with self.assertRaises(v.AcceptanceRefusal):v.verify_package(b,"0"*64)
    def test_duplicate_and_traversal_zip_entries_refuse(self):
        for name in ("overlay/source.py","../escape"):
            with self.subTest(name=name):
                import warnings
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore",UserWarning)
                    b,_=pack(fixture(),lambda z:z.writestr(name,b"bad"))
                with self.assertRaises(v.AcceptanceRefusal):v.verify_package(b,sha(b))
    def test_symlink_metadata_refuses(self):
        def add(z):
            i=zipfile.ZipInfo("link");i.create_system=3;i.external_attr=(stat.S_IFLNK|0o777)<<16;z.writestr(i,"source.py")
        b,_=pack(fixture(),add)
        with self.assertRaises(v.AcceptanceRefusal):v.verify_package(b,sha(b))
    def test_duplicate_base_pin_and_missing_overlay_pin_refuse(self):
        for change in ("duplicate","missing"):
            f=fixture();s=json.loads(f["SPEC.json"])
            if change=="duplicate":s["base_files"]*=2
            else:s["overlay_git_blobs"]={}
            f["SPEC.json"]=json.dumps(s).encode()
            with self.assertRaises(v.AcceptanceRefusal):self.checked(f)
