"""A later sibling scan cannot invalidate an earlier subtree unnoticed."""
import os,unittest
from unittest.mock import patch
import restore as r
import test_restore_root_identity as fixture

class SiblingRebind(unittest.TestCase):
    setUp=fixture.RootIdentity.setUp
    pack=fixture.RootIdentity.pack
    package=fixture.RootIdentity.package
    write_lines=fixture.RootIdentity.write_lines
    args=fixture.RootIdentity.args
    def run_mutation(self,mutation):
        self.pack(('left/data',b'original'),('right/data',b'original'))
        actual=r.verify_archive_tree;scandir=os.scandir;seen=[]
        def changed(root,*args,**kw):
            class AfterListing:
                def __init__(self,path):self.path=path;self.inner=scandir(path)
                def __enter__(self):return self.inner.__enter__()
                def __exit__(self,*args):
                    result=self.inner.__exit__(*args)
                    if self.path.parent==root:
                        if seen:mutation(seen[0])
                        seen.append(self.path)
                    return result
            with patch.object(r.os,'scandir',side_effect=AfterListing):
                return actual(root,*args,**kw)
        with patch.object(r,'verify_archive_tree',side_effect=changed),patch.object(r,'publish',wraps=r.publish) as publish:
            with self.assertRaisesRegex(r.Refusal,'archive tree.*changed'):
                r.restore(self.args())
            publish.assert_not_called()
        self.assertEqual(len(seen),2);self.assertFalse(self.dest.exists())
    def test_earlier_sibling_late_unlisted_file_refused(self):
        self.run_mutation(lambda path:(path/'extra').write_bytes(b'late'))
    def test_earlier_sibling_same_size_mutation_refused(self):
        self.run_mutation(lambda path:(path/'data').write_bytes(b'modified'))
    def test_unchanged_siblings_still_restore(self):
        self.pack(('left/data',b'original'),('right/data',b'original'))
        rct=r.restore(self.args())
        self.assertEqual(rct['archive_tree_path_stage_readbacks'],4)
        self.assertEqual((self.dest/'left/data').read_bytes(),b'original')
