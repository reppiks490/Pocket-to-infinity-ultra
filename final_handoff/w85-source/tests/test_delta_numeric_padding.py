"""Generated regular TAR numeric text cannot hide post-NUL bytes."""
import hashlib,tarfile,unittest
import delta_restore_fixture as r
from test_delta_header import fixture
def changed(data,start,end,raw):
    a=bytearray(data);a[start:end]=raw.ljust(end-start,b'\0')
    a[148:156]=b' '*8
    a[148:156]=('%06o\0 '%sum(a[:512])).encode('ascii')
    return bytes(a)
class NumericPadding(unittest.TestCase):
    def test_post_nul_numeric_bytes_refused(self):
        for fmt in (tarfile.USTAR_FORMAT,tarfile.GNU_FORMAT):
            for start,end,raw in [(124,136,b'1\0ignored'),(108,116,b'0\0extra'),(136,148,b'0\0hidden')]:
                a=changed(fixture(fmt,name='base'),start,end,raw)
                with self.subTest(fmt=fmt,field=start),self.assertRaises(r.RestoreRefusal):
                    r._read_tar(a,hashlib.sha256(a).hexdigest())
    def test_ordinary_zero_and_space_padding_remains(self):
        for fmt in (tarfile.USTAR_FORMAT,tarfile.GNU_FORMAT):
            a=changed(fixture(fmt,name='base'),124,136,b'1\0 ')
            self.assertEqual(r._read_tar(a,hashlib.sha256(a).hexdigest()),{'base':b'x'})
