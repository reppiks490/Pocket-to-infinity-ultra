"""Generated GNU regular header has no extension fields in its tail."""
import hashlib,tarfile,unittest
import delta_restore_fixture as r
from test_delta_header import fixture
from test_delta_path_header_padding import altered
class GnuTail(unittest.TestCase):
    def test_reserved_tail_bytes_refused_after_checksum_repair(self):
        for at in (345,370,386,482,495,500,511):
            raw=altered(fixture(tarfile.GNU_FORMAT,name='base'),at)
            with self.subTest(at=at),self.assertRaises(r.RestoreRefusal):
                r._read_tar(raw,hashlib.sha256(raw).hexdigest())
    def test_generated_gnu_regular_exact(self):
        raw=fixture(tarfile.GNU_FORMAT,name='base')
        self.assertEqual(r._read_tar(raw,hashlib.sha256(raw).hexdigest()),{'base':b'x'})
    def test_ustar_prefix_still_accepted(self):
        name='a'*80+'/'+ 'b'*80;raw=fixture(tarfile.USTAR_FORMAT,name=name)
        self.assertEqual(r._read_tar(raw,hashlib.sha256(raw).hexdigest()),{name:b'x'})
