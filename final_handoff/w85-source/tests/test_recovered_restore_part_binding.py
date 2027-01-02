import unittest,hashlib,os,tempfile,pathlib
from unittest.mock import patch
import restore as r
class RecoveredPartBinding(unittest.TestCase):
    def test_replaced_earlier_part_refuses(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)
            (p/'part0').write_bytes(b'a');(p/'part1').write_bytes(b'b')
            orig=r.regular
            def regular(path):
                if path.name=='part1':
                    (p/'replacement').write_bytes(b'a');os.replace(p/'replacement',p/'part0')
                return orig(path)
            parts=[('part0',hashlib.sha256(b'a').hexdigest()),('part1',hashlib.sha256(b'b').hexdigest())]
            with patch.object(r,'regular',side_effect=regular):
                with self.assertRaises(r.Refusal):r.verify(p,parts,hashlib.sha256(b'ab').hexdigest(),None)
    def test_fdopen_failure_closes_fd(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=pathlib.Path(tmp)/'file';p.write_bytes(b'x')
            seen=[]
            def fail(fd,*a,**kw):
                seen.append(fd);raise OSError('fixture')
            with patch.object(r.os,'fdopen',side_effect=fail):
                with self.assertRaises(OSError):r.regular(p)
            try:
                with self.assertRaises(OSError):os.fstat(seen[0])
            finally:
                try:os.close(seen[0])
                except OSError:pass
