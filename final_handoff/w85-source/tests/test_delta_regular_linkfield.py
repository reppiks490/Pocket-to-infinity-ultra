"""Regular generated fixture members must not carry hidden link declarations."""
import hashlib,io,tarfile,unittest
import delta_restore_fixture as r
from test_delta_header import fixture
from test_delta_path_header_padding import altered
class RegularLinkField(unittest.TestCase):
    def test_explicit_regular_linkname_refused(self):
        out=io.BytesIO()
        with tarfile.open(fileobj=out,mode="w",format=tarfile.USTAR_FORMAT) as t:
            h=tarfile.TarInfo("ordinary");h.size=1;h.linkname="fixture_target"
            t.addfile(h,io.BytesIO(b"x"))
        raw=out.getvalue()
        with self.assertRaises(r.RestoreRefusal):r._read_tar(raw,hashlib.sha256(raw).hexdigest())
    def test_hidden_nonzero_linkname_padding_refused(self):
        raw=altered(fixture(),157+20)
        with self.assertRaises(r.RestoreRefusal):r._read_tar(raw,hashlib.sha256(raw).hexdigest())
    def test_ordinary_generated_profiles(self):
        for fmt in (tarfile.USTAR_FORMAT,tarfile.GNU_FORMAT):
            raw=fixture(fmt=fmt)
            self.assertEqual(r._read_tar(raw,hashlib.sha256(raw).hexdigest()),{"sample":b"x"})
