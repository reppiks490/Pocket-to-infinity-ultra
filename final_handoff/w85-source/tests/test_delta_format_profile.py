"""Only ordinary generated USTAR/GNU magic/version pairs are recognized."""
import hashlib,tarfile,unittest
import delta_restore_fixture as r
from test_delta_header import fixture
from test_delta_path_header_padding import altered
class FormatProfile(unittest.TestCase):
    def test_checksum_repaired_unknown_magic_refused(self):
        for fmt in (tarfile.USTAR_FORMAT,tarfile.GNU_FORMAT):
            a=altered(fixture(fmt,name='base'),257)
            with self.subTest(fmt=fmt),self.assertRaises(r.RestoreRefusal):
                r._read_tar(a,hashlib.sha256(a).hexdigest())
    def test_checksum_repaired_version_refused(self):
        for fmt in (tarfile.USTAR_FORMAT,tarfile.GNU_FORMAT):
            a=altered(fixture(fmt,name='base'),263)
            with self.subTest(fmt=fmt),self.assertRaises(r.RestoreRefusal):
                r._read_tar(a,hashlib.sha256(a).hexdigest())
    def test_generated_regular_profiles(self):
        for fmt in (tarfile.USTAR_FORMAT,tarfile.GNU_FORMAT,tarfile.PAX_FORMAT):
            a=fixture(fmt,name='base')
            self.assertEqual(r._read_tar(a,hashlib.sha256(a).hexdigest()),{'base':b'x'})
