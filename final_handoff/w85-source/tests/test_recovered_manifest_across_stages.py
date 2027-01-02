import unittest,os
from unittest.mock import patch
import restore as r
import test_restore_root_identity as f
class RecoveredManifestAcrossStages(unittest.TestCase):
    setUp=f.RootIdentity.setUp
    package=f.RootIdentity.package
    pack=f.RootIdentity.pack
    write_lines=f.RootIdentity.write_lines
    args=f.RootIdentity.args
    def test_same_bytes_manifest_swap_after_parts(self):
        self.pack(('file',b'fixture'));orig=r.verify
        def mutated(*a,**kw):
            result=orig(*a,**kw)
            p=self.parts/'SHA256SUMS';q=self.parts/'same';q.write_bytes(p.read_bytes());os.replace(q,p)
            return result
        with patch.object(r,'verify',side_effect=mutated):
            with self.assertRaises(r.Refusal):r.restore(self.args())
        self.assertFalse(self.dest.exists())
    def test_success_receipt(self):
        self.pack(('file',b'fixture'))
        receipt=r.restore(self.args())
        self.assertTrue(receipt.get('manifest_path_observation_verified'))
