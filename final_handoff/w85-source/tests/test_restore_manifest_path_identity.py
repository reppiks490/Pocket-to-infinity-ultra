"""Standard SHA256SUMS separator must not consume filename characters."""
import unittest
import test_restore as f
class ManifestPathIdentity(unittest.TestCase):
    setUp=f.RestoreTest.setUp
    package=f.RestoreTest.package
    write_lines=f.RestoreTest.write_lines
    pack=f.RestoreTest.pack
    run_cli=f.RestoreTest.run_cli
    rejected=f.RestoreTest.rejected
    def test_leading_space_does_not_verify_other_file(self):
        self.pack(('plain',b'expected'),(' plain',b'wrong'))
        (self.parts/'files.sha256').write_text(f.digest(b'expected')+'   plain\n')
        self.assertIn('hash mismatch',self.rejected('--files-sums','files.sha256'))
    def test_literal_star_does_not_become_binary_marker(self):
        self.pack(('plain',b'expected'),('*plain',b'wrong'))
        (self.parts/'files.sha256').write_text(f.digest(b'expected')+'  *plain\n')
        self.assertIn('hash mismatch',self.rejected('--files-sums','files.sha256'))
    def test_positive_text_binary_and_leading_space_names(self):
        self.pack((' plain',b'one'),('*plain',b'two'),('ordinary',b'three'))
        (self.parts/'files.sha256').write_text(f.digest(b'one')+'   plain\n'+f.digest(b'two')+' **plain\n'+f.digest(b'three')+'  ordinary\n')
        result=self.run_cli('--files-sums','files.sha256','--require-complete-files')
        self.assertEqual(result['listed_files'],3);self.assertTrue(result['complete_regular_files'])
