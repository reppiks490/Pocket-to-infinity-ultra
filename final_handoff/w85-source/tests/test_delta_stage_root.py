"""A byte-identical replacement tree is not the created stage root."""
from pathlib import Path
import os,shutil,unittest
from unittest.mock import patch
import delta_restore_fixture as r
import test_delta_stage_recheck as fixtures
class RootBinding(unittest.TestCase):
    setUp=fixtures.StageRecheck.setUp
    def test_replaced_root_symlink_refuses_without_publishing_link(self):
        original=r._verify_staged
        saved=self.root/"saved"
        def swap(stage,manifest):
            observed=original(stage,manifest)
            stage.rename(saved);stage.symlink_to(saved,target_is_directory=True)
            return observed
        dest=self.root/"restored"
        with patch.object(r,"_verify_staged",side_effect=swap):
            with self.assertRaises(r.RestoreRefusal):r.restore_fixture(self.a,self.b,self.m,dest)
        self.assertFalse(dest.exists());self.assertFalse(dest.is_symlink())
        self.assertEqual((saved/"fixture/data").read_bytes(),b"one")
        self.assertFalse(list(self.root.glob(".delta-stage-*")))
    def test_replaced_ordinary_root_same_bytes_refuses_and_preserves_replacement(self):
        original=r._verify_staged
        moved=self.root/"saved"
        def swap(stage,manifest):
            observed=original(stage,manifest)
            stage.rename(moved);shutil.copytree(moved,stage)
            return observed
        dest=self.root/"restored"
        with patch.object(r,"_verify_staged",side_effect=swap):
            with self.assertRaises(r.RestoreRefusal):r.restore_fixture(self.a,self.b,self.m,dest)
        self.assertFalse(dest.exists())
        replacement=list(self.root.glob(".delta-stage-*"))
        self.assertEqual(len(replacement),1)
        self.assertEqual((replacement[0]/"fixture/data").read_bytes(),b"one")
    def test_normal_root_still_publishes(self):
        dest=self.root/"restored"
        result=r.restore_fixture(self.a,self.b,self.m,dest)
        self.assertEqual(result["status"],"SYNTHETIC_RESTORE_VERIFIED")
        self.assertFalse(dest.is_symlink())
