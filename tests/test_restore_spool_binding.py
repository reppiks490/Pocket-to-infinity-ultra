"""The anonymous assembled archive must still match verified part bytes."""
import gzip,hashlib,io,unittest
from unittest.mock import patch
import restore as r
from test_restore import tar_bytes
import test_restore_root_identity as f
class SpoolBinding(unittest.TestCase):
    setUp=f.RootIdentity.setUp
    package=f.RootIdentity.package
    pack=f.RootIdentity.pack
    write_lines=f.RootIdentity.write_lines
    args=f.RootIdentity.args
    def test_valid_substitute_archive_refused_before_decoder(self):
        original=gzip.compress(tar_bytes([('file',b'abcdefgh')]),mtime=0)
        changed=gzip.compress(tar_bytes([('file',b'ijklmnop')]),mtime=0)
        self.assertNotEqual(original,changed);self.assertEqual(len(original),len(changed))
        self.package(original);a=self.args();verify=r.verify
        def substitute(directory,pieces,expected,output,limit):
            count=verify(directory,pieces,expected,output,limit)
            output.seek(0);output.write(changed);output.flush();return count
        with patch.object(r,'verify',side_effect=substitute),patch.object(r,'decoded',wraps=r.decoded) as decode,patch.object(r,'publish',wraps=r.publish) as publish:
            with self.assertRaisesRegex(r.Refusal,'archive spool digest mismatch'):r.restore(a)
            decode.assert_not_called();publish.assert_not_called()
        self.assertFalse(self.dest.exists())
    def test_short_output_write_refuses(self):
        self.pack(('file',b'fixture'))
        _,_,expected,pieces=r.manifest(self.parts,'SHA256SUMS',None)
        class ShortWriter(io.BytesIO):
            def write(self,b):return super().write(b[:-1])
        with self.assertRaisesRegex(r.Refusal,'short archive spool write'):r.verify(self.parts,pieces,expected,ShortWriter())
    def test_exact_spool_readback_and_verify_only(self):
        self.pack(('file',b'fixture'));a=self.args();result=r.restore(a)
        self.assertTrue(result['archive_spool_readback_verified']);self.assertEqual((self.dest/'file').read_bytes(),b'fixture')
        a=self.args();a.verify_only=True;a.dest=None
        with patch.object(r,'verify_spool',wraps=r.verify_spool) as spool:
            result=r.restore(a);spool.assert_not_called();self.assertFalse(result['archive_spool_readback_verified'])
