"""Generated single-writer stage boundary controls; no concurrent safety claim."""
import hashlib
import io
import os
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch
import delta_restore_fixture as r

def h(data):return hashlib.sha256(data).hexdigest()
def tar(items):
    f=io.BytesIO()
    with tarfile.open(fileobj=f,mode="w") as a:
        for name,data in items:
            t=tarfile.TarInfo(name); t.size=len(data); a.addfile(t,io.BytesIO(data))
    return f.getvalue()

class StageRecheck(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
        self.a=tar([("fixture/data",b"one")]);self.b=tar([("fixture/next",b"two")])
        self.m={"scope":"synthetic_fixture","base_sha256":h(self.a),"delta_sha256":h(self.b),
                "base_files":{"fixture/data":h(b"one")},
                "operations":[{"op":"add","path":"fixture/next"}],
                "final_files":{"fixture/data":h(b"one"),"fixture/next":h(b"two")},"sqlite_paths":[]}
    def assert_late_refused(self,mutation):
        verify=r._verify_staged
        def late(stage,manifest):
            observed=verify(stage,manifest)
            mutation(stage)
            return observed
        with patch.object(r,"_verify_staged",side_effect=late):
            with self.assertRaises(r.RestoreRefusal):
                r.restore_fixture(self.a,self.b,self.m,self.root/"restored")
        self.assertFalse((self.root/"restored").exists())
        self.assertFalse(list(self.root.glob(".delta-stage-*")))
    def test_after_readback_same_size_byte_change_refuses(self):
        self.assert_late_refused(lambda stage:(stage/"fixture/data").write_bytes(b"bad"))
    def test_after_readback_extra_empty_directory_refuses(self):
        self.assert_late_refused(lambda stage:(stage/"unexpected").mkdir())
    def test_after_readback_hardlink_same_bytes_refuses(self):
        witness=self.root/"ordinary_source";witness.write_bytes(b"one")
        def change(stage):
            p=stage/"fixture/data"; p.unlink(); os.link(witness,p)
        self.assert_late_refused(change)
        self.assertEqual(witness.read_bytes(),b"one")
    def test_valid_tree_readback_matches_independent_bytes(self):
        result=r.restore_fixture(self.a,self.b,self.m,self.root/"restored")
        p=self.root/"restored"/"fixture"
        self.assertEqual((p/"data").read_bytes(),b"one")
        self.assertEqual((p/"next").read_bytes(),b"two")
        self.assertEqual(result["status"],"SYNTHETIC_RESTORE_VERIFIED")
        self.assertFalse(result["durable_publication_verified"])
