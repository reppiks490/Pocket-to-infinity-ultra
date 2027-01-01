"""Explicit tar member path identity cannot inflate a restored member receipt."""
import tarfile,unittest
import test_restore as f
class UniqueMembers(unittest.TestCase):
    setUp=f.RestoreTest.setUp
    package=f.RestoreTest.package
    write_lines=f.RestoreTest.write_lines
    pack=f.RestoreTest.pack
    run_cli=f.RestoreTest.run_cli
    rejected=f.RestoreTest.rejected
    def test_duplicate_explicit_directory_refuses(self):
        self.pack(('folder',(tarfile.DIRTYPE,'')),('folder',(tarfile.DIRTYPE,'')),('folder/data',b'x'))
        self.assertIn('duplicate',self.rejected())
    def test_dot_slash_alias_refuses(self):
        self.pack(('./shared',(tarfile.DIRTYPE,'')),('shared/',(tarfile.DIRTYPE,'')),('shared/data',b'x'))
        self.assertIn('duplicate',self.rejected())
    def test_duplicate_root_entry_refuses(self):
        self.pack(('.',(tarfile.DIRTYPE,'')),('./',(tarfile.DIRTYPE,'')),('data',b'x'))
        self.assertIn('duplicate',self.rejected())
    def test_implicit_parent_then_explicit_once_retained(self):
        self.pack(('a/b/data',b'x'),('a/b',(tarfile.DIRTYPE,'')),('a',(tarfile.DIRTYPE,'')),('./',(tarfile.DIRTYPE,'')))
        r=self.run_cli();self.assertEqual(r['members'],4);self.assertEqual(r['unique_explicit_member_paths'],4);self.assertEqual((self.dest/'a/b/data').read_bytes(),b'x')
    def test_duplicate_file_or_link_path_refuses_before_publication(self):
        for members in [(('x',b'a'),('x',b'b')),(('x',b'a'),('./x',(tarfile.SYMTYPE,'y'))),(('x',(tarfile.SYMTYPE,'y')),('x',(tarfile.DIRTYPE,'')))]:
            self.pack(*members);self.assertIn('duplicate',self.rejected())
