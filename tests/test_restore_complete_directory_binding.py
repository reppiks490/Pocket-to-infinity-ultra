"""Complete file receipts must rebind observed directory membership."""
from pathlib import Path
from unittest.mock import patch
import unittest,restore as r
import test_restore_cross_check_binding as f

class CompleteDirectoryBinding(unittest.TestCase):
    setUp=f.CrossCheckBinding.setUp
    package=f.CrossCheckBinding.package
    pack=f.CrossCheckBinding.pack
    write_lines=f.CrossCheckBinding.write_lines
    args=f.CrossCheckBinding.args
    prepare=f.CrossCheckBinding.prepare
    def check_mutation(self,nested):
        a=self.prepare();old=r.os.walk
        def changed(root,*args,**kwargs):
            for entry in old(root,*args,**kwargs):
                yield entry
                p=Path(entry[0])
                if (p.name=='index')==nested and (nested or p==root):
                    (p/'unlisted').write_bytes(b'extra')
        with patch.object(r.os,'walk',side_effect=changed),patch.object(r,'publish',wraps=r.publish) as publish:
            with self.assertRaises(r.Refusal):r.restore(a)
            publish.assert_not_called()
        self.assertFalse(self.dest.exists())
    def test_root_new_member_after_listing_refuses(self):self.check_mutation(False)
    def test_nested_new_member_after_listing_refuses(self):self.check_mutation(True)
    def test_complete_unchanged_directory_positive(self):
        a=self.prepare();result=r.restore(a)
        self.assertTrue(result['complete_regular_files']);self.assertEqual((self.dest/'file').read_bytes(),b'original')
