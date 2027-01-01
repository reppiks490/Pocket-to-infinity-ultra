"""Final tree closure must retain the exact earlier payload/link observations."""
import unittest,tarfile,os
from unittest.mock import patch
import restore as r
import test_restore_root_identity as f
class FinalObservationBinding(unittest.TestCase):
    setUp=f.RootIdentity.setUp
    pack=f.RootIdentity.pack
    package=f.RootIdentity.package
    write_lines=f.RootIdentity.write_lines
    args=f.RootIdentity.args
    def prepare(self):
        self.pack(('first',b'original'),('second',b'second'),('alias',(tarfile.SYMTYPE,'first')),('hard',(tarfile.LNKTYPE,'second')))
    def test_same_size_after_payload_readback_refuses(self):
        self.prepare();original=r.verify_regular_receipts
        def changed(root,*args,**kw):
            result=original(root,*args,**kw);(root/'first').write_bytes(b'modified');return result
        with patch.object(r,'verify_regular_receipts',side_effect=changed),patch.object(r,'publish',wraps=r.publish) as publish:
            with self.assertRaisesRegex(r.Refusal,'archive tree.*observation'):r.restore(self.args())
            publish.assert_not_called()
        self.assertFalse(self.dest.exists())
    def test_symlink_substitution_after_link_verification_refuses(self):
        self.prepare();original=r.verify_link_receipts
        def changed(root,*args,**kw):
            result=original(root,*args,**kw);p=root/'alias';p.unlink();p.symlink_to('second');return result
        with patch.object(r,'verify_link_receipts',side_effect=changed),patch.object(r,'publish',wraps=r.publish) as publish:
            with self.assertRaisesRegex(r.Refusal,'archive tree.*observation'):r.restore(self.args())
            publish.assert_not_called()
        self.assertFalse(self.dest.exists())
    def test_hardlink_replacement_with_same_bytes_refuses(self):
        self.prepare();original=r.verify_link_receipts
        def changed(root,*args,**kw):
            result=original(root,*args,**kw);p=root/'hard';p.unlink();p.write_bytes(b'second');return result
        with patch.object(r,'verify_link_receipts',side_effect=changed),patch.object(r,'publish',wraps=r.publish) as publish:
            with self.assertRaisesRegex(r.Refusal,'archive tree.*observation'):r.restore(self.args())
            publish.assert_not_called()
        self.assertFalse(self.dest.exists())
    def test_positive_preserves_all_explicit_paths(self):
        self.prepare();receipt=r.restore(self.args());self.assertEqual(receipt['archive_tree_path_stage_readbacks'],4);self.assertEqual(receipt['archive_tree_non_directory_observations_rebound'],4)
        self.assertEqual((self.dest/'alias').readlink().as_posix(),'first');self.assertEqual((self.dest/'second').stat().st_ino,(self.dest/'hard').stat().st_ino)
    def test_directory_changes_after_enumeration_refuse(self):
        self.prepare();original=r.verify_archive_tree;scandir=os.scandir
        def changed(root,*args,**kw):
            class AfterListing:
                def __init__(self,path):self.path=path;self.inner=scandir(path)
                def __enter__(self):return self.inner.__enter__()
                def __exit__(self,*a):
                    result=self.inner.__exit__(*a)
                    if self.path==root:(root/'late').write_bytes(b'late')
                    return result
            with patch.object(r.os,'scandir',side_effect=AfterListing):return original(root,*args,**kw)
        with patch.object(r,'verify_archive_tree',side_effect=changed),patch.object(r,'publish',wraps=r.publish) as publish:
            with self.assertRaisesRegex(r.Refusal,'directory changed during traversal'):r.restore(self.args())
            publish.assert_not_called()
        self.assertFalse(self.dest.exists())
