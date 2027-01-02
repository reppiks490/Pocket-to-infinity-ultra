"""Generated USTAR reserved tail must not hide checksum-repaired data."""
import hashlib,tarfile,unittest
import delta_restore_fixture as r
from test_delta_header import fixture
from test_delta_path_header_padding import altered
class ReservedHeader(unittest.TestCase):
    def test_nonzero_first_reserved_byte_refused(self):
        a=altered(fixture(name="base"),500)
        with self.assertRaises(r.RestoreRefusal):r._read_tar(a,hashlib.sha256(a).hexdigest())
    def test_nonzero_final_reserved_byte_refused(self):
        a=altered(fixture(name="base"),511)
        with self.assertRaises(r.RestoreRefusal):r._read_tar(a,hashlib.sha256(a).hexdigest())
    def test_ordinary_ustar_and_gnu_keep_accepted_profile(self):
        for fmt in (tarfile.USTAR_FORMAT,tarfile.GNU_FORMAT):
            a=fixture(fmt,name="base")
            self.assertEqual(r._read_tar(a,hashlib.sha256(a).hexdigest()),{"base":b"x"})
