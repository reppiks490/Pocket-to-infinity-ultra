import hashlib,io,pathlib,sys,tarfile,tempfile,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import delta_restore_fixture as r

def fixture(fmt=tarfile.USTAR_FORMAT, name="sample", typ=tarfile.REGTYPE, pax=None, global_pax=None):
    b=io.BytesIO()
    with tarfile.open(fileobj=b,mode="w",format=fmt,pax_headers=global_pax) as t:
        info=tarfile.TarInfo(name)
        info.type=typ
        info.size=1
        if pax is not None:info.pax_headers=pax
        t.addfile(info,io.BytesIO(b"x"))
    return b.getvalue()

class StrictHeader(unittest.TestCase):
    def test_ordinary_and_ustar_prefix(self):
        for name in ("sample","a"*80+"/"+"b"*80):
            with self.subTest(name=name):
                raw=fixture(name=name)
                self.assertEqual(r._read_tar(raw,hashlib.sha256(raw).hexdigest()),{name:b"x"})
    def test_extensions_and_special_regular_alias_refuse(self):
        for label,raw in (
            ("pax path",fixture(tarfile.PAX_FORMAT,pax={"path":"renamed"})),
            ("pax global",fixture(tarfile.PAX_FORMAT,global_pax={"comment":"synthetic"})),
            ("gnu longname",fixture(tarfile.GNU_FORMAT,name="a"*120)),
            ("contiguous",fixture(typ=tarfile.CONTTYPE)),
        ):
            with self.subTest(label=label):
                with self.assertRaises(r.RestoreRefusal):
                    r._read_tar(raw,hashlib.sha256(raw).hexdigest())
    def test_metadata_refusal_before_stage_and_publication(self):
        base=fixture(name="base")
        delta=fixture(tarfile.PAX_FORMAT,pax={"path":"changed"})
        h=lambda value:hashlib.sha256(value).hexdigest()
        manifest={"scope":"synthetic_fixture","base_sha256":h(base),"delta_sha256":h(delta),
                  "base_files":{"base":h(b"x")},"operations":[{"op":"add","path":"changed"}],
                  "final_files":{"base":h(b"x"),"changed":h(b"x")},"sqlite_paths":[]}
        with tempfile.TemporaryDirectory() as parent:
            dest=pathlib.Path(parent)/"restored"
            with self.assertRaises(r.RestoreRefusal):
                r.restore_fixture(base,delta,manifest,dest)
            self.assertEqual(list(pathlib.Path(parent).iterdir()),[])
if __name__=="__main__":unittest.main()
