"""Strict generated TAR path fields cannot hide bytes after first NUL."""
import hashlib,unittest
import delta_restore_fixture as r
from test_delta_header import fixture
def altered(raw,index):
    h=bytearray(raw[:512]);h[index]=ord("Z")
    h[148:156]=b" "*8
    h[148:156]=("%06o\0 "%sum(h)).encode("ascii")
    return bytes(h)+raw[512:]
class PathHeaderPadding(unittest.TestCase):
    def test_nonzero_name_padding_refuses_even_with_valid_header_checksum(self):
        raw=altered(fixture(name="base"),10)
        with self.assertRaises(r.RestoreRefusal):r._read_tar(raw,hashlib.sha256(raw).hexdigest())
    def test_nonzero_ustar_prefix_padding_refuses(self):
        raw=altered(fixture(name="a"*80+"/"+"b"*80),345+90)
        with self.assertRaises(r.RestoreRefusal):r._read_tar(raw,hashlib.sha256(raw).hexdigest())
    def test_ordinary_ustar_path_fields_still_roundtrip(self):
        for name in ("a"*100,"a"*80+"/"+"b"*80,"simple"):
            raw=fixture(name=name)
            self.assertEqual(r._read_tar(raw,hashlib.sha256(raw).hexdigest()),{name:b"x"})
if __name__=="__main__":unittest.main()
