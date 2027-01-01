"""The release manifest must still identify the bytes measured during read."""
import hashlib,pathlib,tempfile,unittest
from contextlib import contextmanager
from unittest.mock import patch
import restore
class ReleaseManifestStability(unittest.TestCase):
    def fixture(self,d):
        p=d/'SHA256SUMS';h=hashlib.sha256(b'fixture').hexdigest()
        raw=(h+'  archive.tar.gz\n'+h+'  part-0\n').encode()
        p.write_bytes(raw);return p,raw
    def test_manifest_replaced_after_descriptor_read_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=pathlib.Path(tmp);p,raw=self.fixture(d);regular=restore.regular
            @contextmanager
            def swapped(path):
                with regular(path) as f:
                    class Reader:
                        def fileno(self):return f.fileno()
                        def read(self,n):
                            result=f.read(n)
                            q=d/'substitute';q.write_bytes(raw);q.replace(p)
                            return result
                    yield Reader()
            with patch.object(restore,'regular',swapped):
                with self.assertRaises(restore.Refusal) as e:restore.manifest(d,p.name,hashlib.sha256(raw).hexdigest())
                self.assertIn('changed',str(e.exception))
    def test_in_place_manifest_change_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=pathlib.Path(tmp);p,raw=self.fixture(d);regular=restore.regular
            @contextmanager
            def mutated(path):
                with regular(path) as f:
                    class Reader:
                        def fileno(self):return f.fileno()
                        def read(self,n):
                            result=f.read(n);p.write_bytes(raw+b'# late\n');return result
                    yield Reader()
            with patch.object(restore,'regular',mutated):
                with self.assertRaises(restore.Refusal):restore.manifest(d,p.name,None)
    def test_valid_pin_and_unpinned_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=pathlib.Path(tmp);p,raw=self.fixture(d);h=hashlib.sha256(raw).hexdigest()
            self.assertEqual(restore.manifest(d,p.name,h),restore.manifest(d,p.name,None))
