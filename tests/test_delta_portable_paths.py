"""Portable lexical fixture names only; no Windows filesystem claims."""
import hashlib,io,tarfile,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import delta_restore_fixture as r

def h(data):return hashlib.sha256(data).hexdigest()
def archive(files):
    stream=io.BytesIO()
    with tarfile.open(fileobj=stream,mode="w") as t:
        for name,data in files.items():
            info=tarfile.TarInfo(name);info.size=len(data)
            t.addfile(info,io.BytesIO(data))
    return stream.getvalue()

def manifest(files):
    base=archive(files);delta=archive({})
    inv={name:h(data) for name,data in files.items()}
    return base,delta,{"scope":"synthetic_fixture","base_sha256":h(base),
        "delta_sha256":h(delta),"base_files":inv,"operations":[],
        "final_files":inv,"sqlite_paths":[]}

class PortablePaths(unittest.TestCase):
    def refuse_before_stage(self,files):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"restored"
            with patch.object(r.tempfile,"mkdtemp",side_effect=AssertionError("staging attempted")) as stage:
                with self.assertRaises(r.RestoreRefusal):
                    r.restore_fixture(*manifest(files),dest)
                stage.assert_not_called()
            self.assertFalse(dest.exists())

    def test_nonportable_windows_names_refused(self):
        for name in ("C:fixture","C:/fixture","data:stream","aux.txt",
                     "dir/COM1.ext","dir/CONIN$","edge.","edge ",
                     "a?b","a*b","a|b","a<b",'a"b'):
            with self.subTest(name=name):
                self.refuse_before_stage({name:b"x"})

    def test_case_aliases_and_case_prefix_conflicts_refused(self):
        for names in (("Fixture","fixture"),("Data/a","data/b"),
                      ("Folder","folder/child")):
            with self.subTest(names=names):
                self.refuse_before_stage(dict.fromkeys(names,b"x"))

    def test_portable_names_preserve_case_and_spaces(self):
        files={"Data/Case.txt":b"x","Data/space here.txt":b"y","other/COM10.ext":b"z"}
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"restored"
            receipt=r.restore_fixture(*manifest(files),dest)
            self.assertEqual(receipt["status"],"SYNTHETIC_RESTORE_VERIFIED")
            for name,data in files.items():self.assertEqual((dest/name).read_bytes(),data)
