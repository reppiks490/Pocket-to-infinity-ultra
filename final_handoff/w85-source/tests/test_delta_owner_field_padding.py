import hashlib,io,tarfile,unittest
from test_delta_path_header_padding import altered
import delta_restore_fixture as r
def named(fmt):
    b=io.BytesIO()
    with tarfile.open(fileobj=b,mode='w',format=fmt) as t:
        i=tarfile.TarInfo('base');i.size=1;i.uname='fixture';i.gname='group'
        t.addfile(i,io.BytesIO(b'x'))
    return b.getvalue()
class OwnerFieldPadding(unittest.TestCase):
    def test_uname_hidden_padding_refused(self):
        for fmt in (tarfile.USTAR_FORMAT,tarfile.GNU_FORMAT):
            a=altered(named(fmt),265+12)
            with self.subTest(fmt=fmt),self.assertRaises(r.RestoreRefusal):r._read_tar(a,hashlib.sha256(a).hexdigest())
    def test_gname_hidden_padding_refused(self):
        for fmt in (tarfile.USTAR_FORMAT,tarfile.GNU_FORMAT):
            a=altered(named(fmt),297+8)
            with self.subTest(fmt=fmt),self.assertRaises(r.RestoreRefusal):r._read_tar(a,hashlib.sha256(a).hexdigest())
    def test_ordinary_named_owner_group_roundtrip(self):
        for fmt in (tarfile.USTAR_FORMAT,tarfile.GNU_FORMAT):
            a=named(fmt)
            self.assertEqual(r._read_tar(a,hashlib.sha256(a).hexdigest()),{'base':b'x'})
