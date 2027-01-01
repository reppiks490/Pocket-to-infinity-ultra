"""Only one LF/CRLF line ending may be removed from a checksum path."""
import unittest
import test_restore as f
class PhysicalLines(unittest.TestCase):
    setUp=f.RestoreTest.setUp
    package=f.RestoreTest.package
    write_lines=f.RestoreTest.write_lines
    pack=f.RestoreTest.pack
    run_cli=f.RestoreTest.run_cli
    rejected=f.RestoreTest.rejected
    def test_extra_raw_carriage_return_does_not_verify_different_file(self):
        for i,ending in enumerate((b"\r\r\n",b"\r")):
            with self.subTest(ending=ending):
                self.dest=self.root/("line-case-"+str(i))
                self.pack(('plain',b'expected'),('plain\r',b'wrong'))
                (self.parts/'files.sha256').write_bytes((f.digest(b'expected')+'  plain').encode()+ending)
                self.assertIn("physical",self.rejected("--files-sums","files.sha256"))
    def test_unmarked_alternate_release_line_delimiter_refused(self):
        self.pack(('plain',b'expected'))
        original=self.sums.read_bytes()
        self.sums.write_bytes(original.replace(b"\n",b"\r"))
        self.assertIn("physical",self.rejected())
    def test_normal_lf_crlf_and_final_unterminated_line(self):
        self.pack(('one',b'1'),('two',b'2'),('three',b'3'))
        data=(f.digest(b'1')+'  one\r\n'+f.digest(b'2')+'  two\n'+f.digest(b'3')+'  three').encode()
        (self.parts/'files.sha256').write_bytes(data)
        r=self.run_cli('--files-sums','files.sha256','--require-complete-files')
        self.assertEqual(r['listed_files'],3);self.assertTrue(r['complete_regular_files'])
