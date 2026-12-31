"""Archive stream closure for generated uncompressed fixture bytes."""
import hashlib
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from delta_restore_fixture import RestoreRefusal, restore_fixture

def h(data):
    return hashlib.sha256(data).hexdigest()

def tar(items):
    out=io.BytesIO()
    with tarfile.open(fileobj=out,mode="w") as a:
        for name,data in items:
            member=tarfile.TarInfo(name)
            member.size=len(data)
            a.addfile(member,io.BytesIO(data))
    return out.getvalue()

class StreamClosure(unittest.TestCase):
    def perform(self,base,delta,expected_success=False):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"result"
            manifest={"scope":"synthetic_fixture","base_sha256":h(base),"delta_sha256":h(delta),
                      "base_files":{"base":h(b"a")},"operations":[{"op":"add","path":"next"}],
                      "final_files":{"base":h(b"a"),"next":h(b"b")},"sqlite_paths":[]}
            if expected_success:
                out=restore_fixture(base,delta,manifest,dest)
                self.assertEqual(out["status"],"SYNTHETIC_RESTORE_VERIFIED")
                self.assertEqual({p.name:p.read_bytes() for p in dest.iterdir()},{"base":b"a","next":b"b"})
                self.assertFalse(out["actual_archive_verified"])
            else:
                with self.assertRaises(RestoreRefusal):
                    restore_fixture(base,delta,manifest,dest)
                self.assertFalse(dest.exists())
                self.assertFalse(list(Path(tmp).glob(".delta-stage-*")))

    def test_concatenated_generated_base_and_delta_refuse(self):
        base=tar([("base",b"a")])
        delta=tar([("next",b"b")])
        other=tar([("unlisted",b"fixture")])
        for a,b in [(base+other,delta),(base,delta+other)]:
            with self.subTest(side="base" if a!=base else "delta"):
                self.perform(a,b)

    def test_truncated_or_nonzero_trailer_refuses(self):
        base=tar([("base",b"a")])
        delta=tar([("next",b"b")])
        # The member header+payload block is 1024 bytes. Two zero EOF
        # blocks must follow; an extra nonzero record must not disappear.
        for defective in (base[:1024],base[:1536],base+b"x"+bytes(511)):
            with self.subTest(length=len(defective)):
                self.perform(defective,delta)

    def test_standard_and_minimum_legal_zero_trailer(self):
        base=tar([("base",b"a")])
        delta=tar([("next",b"b")])
        self.perform(base,delta,True)
        self.perform(base[:2048],delta[:2048],True)
        self.perform(base+bytes(512),delta,True)
