"""Generated manifest and staged byte closure receipts, not real custody."""
import copy
import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import delta_restore_fixture as r

def h(b):return hashlib.sha256(b).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
def tar(items):
    f=io.BytesIO()
    with tarfile.open(fileobj=f,mode="w") as a:
        for name,data in items:
            i=tarfile.TarInfo(name);i.size=len(data);a.addfile(i,io.BytesIO(data))
    return f.getvalue()

class ManifestBinding(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.a=tar([("fixture_old",b"a")]);self.b=tar([("fixture_new",b"b")])
        self.m={"scope":"synthetic_fixture","base_sha256":h(self.a),"delta_sha256":h(self.b),"base_files":{"fixture_old":h(b"a")},
                "operations":[{"op":"delete","path":"fixture_old","old_sha256":h(b"a")},{"op":"add","path":"fixture_new"}],
                "final_files":{"fixture_new":h(b"b")},"sqlite_paths":[]}
    def run_fixture(self,name,manifest=None,**kwargs):
        return r.restore_fixture(self.a,self.b,manifest if manifest is not None else self.m,self.root/name,**kwargs)
    def test_matching_manifest_pin_and_staged_inventory(self):
        pin=h(canon(self.m))
        x=self.run_fixture("one",trusted_manifest_sha256=pin)
        self.assertEqual(x["manifest_sha256"],pin)
        self.assertTrue(x["manifest_pin_verified"])
        self.assertEqual(x["verified_base_sha256"],h(self.a))
        self.assertEqual(x["verified_delta_sha256"],h(self.b))
        self.assertEqual(x["verified_staged_inventory_sha256"],h(canon(self.m["final_files"])))
        self.assertEqual((self.root/"one"/"fixture_new").read_bytes(),b"b")
        self.assertFalse(x["durable_publication_verified"])
        self.assertFalse(x["actual_archive_verified"])
        self.assertFalse(x["source_authenticity_verified"])
        self.assertNotIn("fixture_new",json.dumps(x))
    def test_wrong_manifest_pin_refuses_without_staging(self):
        for name,pin in [("one","0"*64),("two","invalid")]:
            with self.subTest(name=name),self.assertRaises(r.RestoreRefusal):
                self.run_fixture(name,trusted_manifest_sha256=pin)
        self.assertEqual(list(self.root.iterdir()),[])
    def test_absent_pin_explicitly_unverified_and_canonical_key_order(self):
        x=self.run_fixture("one")
        y=self.run_fixture("two",dict(reversed(list(self.m.items()))),trusted_manifest_sha256=h(canon(self.m)))
        self.assertFalse(x["manifest_pin_verified"])
        self.assertTrue(y["manifest_pin_verified"])
        self.assertEqual(x["manifest_sha256"],y["manifest_sha256"])
    def test_changed_order_same_final_inventory_refuses_old_manifest_pin(self):
        changed=copy.deepcopy(self.m);changed["operations"].reverse()
        old=self.run_fixture("old",trusted_manifest_sha256=h(canon(self.m)))
        with self.assertRaises(r.RestoreRefusal):self.run_fixture("wrong",changed,trusted_manifest_sha256=h(canon(self.m)))
        self.assertFalse((self.root/"wrong").exists())
        new=self.run_fixture("new",changed,trusted_manifest_sha256=h(canon(changed)))
        self.assertNotEqual(old["manifest_sha256"],new["manifest_sha256"])
        self.assertEqual(old["verified_staged_inventory_sha256"],new["verified_staged_inventory_sha256"])
    def test_correct_manifest_pin_does_not_cure_corrupt_payload(self):
        with self.assertRaises(r.RestoreRefusal):
            r.restore_fixture(self.a,self.b+b"x",self.m,self.root/"bad",trusted_manifest_sha256=h(canon(self.m)))
        self.assertFalse((self.root/"bad").exists())


    def test_manifest_mutation_after_staged_readback_refuses(self):
        verify=r._verify_staged
        for name,bad in [("one",False),("two",True)]:
            manifest=copy.deepcopy(self.m)
            def mutate(stage,m):
                result=verify(stage,m)
                if bad:m["operations"]=object()
                else:m["operations"].reverse()
                return result
            with self.subTest(name=name),patch.object(r,"_verify_staged",side_effect=mutate):
                with self.assertRaises(r.RestoreRefusal):
                    self.run_fixture(name,manifest,trusted_manifest_sha256=h(canon(manifest)))
            self.assertFalse((self.root/name).exists())
            self.assertFalse(list(self.root.glob(".delta-stage-*")))
