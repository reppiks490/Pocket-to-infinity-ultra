"""Synthetic non-executable ZIP admission/merge helper controls."""
import hashlib,json,stat,tempfile,unittest,zipfile
from pathlib import Path
import joined_acceptance as m

def zwrite(path,files):
    with zipfile.ZipFile(path,"w") as z:
        for n,b in files.items():z.writestr(n,b)
def info(p):
    b=p.read_bytes();return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest())
def manifest(files):return "".join(hashlib.sha256(b).hexdigest()+"  "+p+"\n" for p,b in sorted(files.items())).encode()
class Tests(unittest.TestCase):
    def test_identical_collision(self):
        a,b={"portable_lattice/x.py":b"#a"},{"portable_lattice/x.py":b"#a","portable_lattice/y.py":b"#b"}
        joined,collisions,segregated=m.join_members([("A",a),("B",b)])
        self.assertEqual(joined,{**a,**b});self.assertEqual(collisions[0]["path"],"portable_lattice/x.py");self.assertFalse(segregated)
    def test_substantive_collision_refuses(self):
        with self.assertRaises(ValueError):m.join_members([("A",{"portable_lattice/x.py":b"a"}),("B",{"portable_lattice/x.py":b"b"})])
    def test_root_manifest_segregated(self):
        joined,collisions,s=m.join_members([("A",{"SHA256SUMS":b"one","portable_lattice/x.py":b"a"}),("B",{"SHA256SUMS":b"two","portable_lattice/y.py":b"b"})])
        self.assertNotIn("SHA256SUMS",joined);self.assertEqual(s,{"A":b"one","B":b"two"})
    def test_archive_path_and_pin(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"a.zip";base={"portable_lattice/x.py":b"# synthetic inert"}
            zwrite(p,dict(base,SHA256SUMS=manifest(base)))
            a=m.archive_files(p,info(p));self.assertEqual(a["portable_lattice/x.py"],base["portable_lattice/x.py"])
            with self.assertRaises(ValueError):m.archive_files(p,dict(info(p),sha256="0"*64))
            for unsafe in ("../bad.py","/absolute.py","portable_lattice/../bad.py","portable_lattice/x.pyc","portable_lattice/hidden.zip","bad.py"):
                zwrite(p,{unsafe:b"inert","SHA256SUMS":b""})
                with self.assertRaises(ValueError):m.archive_files(p,info(p))
    def test_manifest_omission_and_digest(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"a.zip";base={"portable_lattice/x.py":b"# synthetic inert"}
            for sha in (b"",b"0"*64+b"  portable_lattice/x.py\n"):
                zwrite(p,dict(base,SHA256SUMS=sha))
                with self.assertRaises(ValueError):m.archive_files(p,info(p))
    def test_duplicate_member_symlink_and_index_refuse(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"a.zip"
            with zipfile.ZipFile(p,"w") as z:
                import warnings
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    z.writestr("portable_lattice/x.py",b"#a")
                    z.writestr("portable_lattice/x.py",b"#b")
                z.writestr("SHA256SUMS",b"")
            with self.assertRaises(ValueError):m.archive_files(p,info(p))
            with zipfile.ZipFile(p,"w") as z:
                i=zipfile.ZipInfo("portable_lattice/x.py");i.create_system=3;i.external_attr=(stat.S_IFLNK|0o777)<<16
                z.writestr(i,b"target");z.writestr("SHA256SUMS",b"")
            with self.assertRaises(ValueError):m.archive_files(p,info(p))
            b=b"# inert"
            item=dict(path="portable_lattice/x.py",bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest())
            files={"portable_lattice/x.py":b,"portable_lattice/PACKAGE_INDEX.json":json.dumps([item,item]).encode()}
            zwrite(p,dict(files,SHA256SUMS=manifest(files)))
            with self.assertRaises(ValueError):m.archive_files(p,info(p))
    def test_refusal_has_no_emitted_ledger_not_zero_calls(self):
        receipt=json.loads(Path(__file__).with_name("joined.expected.json").read_bytes())
        for mode in ("separate_original_results","joined_same_tree_results"):
            rows={r["slice"]:r for r in receipt[mode]}
            for s in ("A","C"):
                negative=rows[s]["negative"]
                self.assertIn("emitted_family_ledger",negative)
                self.assertIsNone(negative["emitted_family_ledger"])
                self.assertEqual(negative["credited_families"],[])
                self.assertNotIn("executed_families",negative)
            self.assertEqual(rows["B"]["negative"]["executed_families"],["L08","L07","L02"])
            self.assertEqual(rows["E"]["negative"]["executed_families"],["L10","L12"])
    def test_snapshot_refuses_added_and_modified(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);expected={"portable_lattice/x.py":b"#inert"}
            m.install(p,expected);self.assertEqual(m.snapshot(p),m.fingerprint(expected))
            (p/"portable_lattice/x.py").write_text("changed")
            self.assertNotEqual(m.snapshot(p),m.fingerprint(expected))
            (p/"portable_lattice/new.py").write_text("extra")
            self.assertNotEqual(m.snapshot(p),m.fingerprint(expected))
if __name__=="__main__":unittest.main()
