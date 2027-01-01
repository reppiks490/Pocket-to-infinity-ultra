"""Quarantined restore must publish the same private stage root it created."""
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch
import unittest
import restore as r
import test_restore as fixtures
class RootIdentity(unittest.TestCase):
    setUp=fixtures.RestoreTest.setUp
    pack=fixtures.RestoreTest.pack
    package=fixtures.RestoreTest.package
    write_lines=fixtures.RestoreTest.write_lines
    def args(self,expect=None):
        return SimpleNamespace(max_archive_bytes=100000,max_bytes=100000,max_members=10,expect_records=expect,expect_local=None,expect_remote=None,parts_dir=self.parts,sums='SHA256SUMS',manifest_sha256=None,verify_only=False,dest=self.dest,files_sums=None,files_manifest_sha256=None,require_complete_files=False)
    def replace(self,root):
        root.rename(root.parent/'original')
        root.mkdir();(root/'substitute').write_bytes(b'fixture')
    def test_stage_replaced_during_unpack_refused(self):
        self.pack(('file',b'fixture'));original=r.unpack
        def mutated(stream,root,*args):
            result=original(stream,root,*args);self.replace(root);return result
        with patch.object(r,'unpack',side_effect=mutated),patch.object(r,'publish',wraps=r.publish) as publish:
            with self.assertRaises(r.Refusal):r.restore(self.args())
            publish.assert_not_called()
        self.assertFalse(self.dest.exists())
    def test_stage_replaced_after_verification_refused(self):
        self.pack(('file',b'fixture'))
        def mutated(root,counts):self.replace(root);return counts
        with patch.object(r,'check_registry',side_effect=mutated),patch.object(r,'publish',wraps=r.publish) as publish:
            with self.assertRaises(r.Refusal):r.restore(self.args(expect=1))
            publish.assert_not_called()
        self.assertFalse(self.dest.exists())
    def test_original_stage_preserved(self):
        self.pack(('file',b'fixture'))
        self.assertEqual(r.restore(self.args())['status'],'RESTORED_QUARANTINED')
        self.assertEqual((self.dest/'file').read_bytes(),b'fixture')
