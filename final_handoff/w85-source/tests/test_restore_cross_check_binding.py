"""Registry count and individual file receipts must describe the same stage."""
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
import sqlite3,unittest
import restore as r
import test_restore_root_identity as f
import test_restore as fixtures
class CrossCheckBinding(unittest.TestCase):
    setUp=f.RootIdentity.setUp
    package=f.RootIdentity.package
    pack=f.RootIdentity.pack
    write_lines=f.RootIdentity.write_lines
    args=f.RootIdentity.args
    def prepare(self):
        db=self.root/'source.sqlite'
        with closing(sqlite3.connect(db)) as c,c:
            c.executescript("CREATE TABLE records(idx,kind);INSERT INTO records VALUES(1,'local')")
        raw=db.read_bytes();self.pack(('index/catalog.sqlite',raw),('file',b'original'))
        (self.parts/'files.sha256').write_text(fixtures.digest(raw)+'  index/catalog.sqlite\n'+fixtures.digest(b'original')+'  file\n')
        a=self.args(expect=1);a.files_sums='files.sha256';a.require_complete_files=True
        return a
    def test_mutation_between_registry_and_file_receipt_refuses(self):
        a=self.prepare();old=r.check_registry
        def changed(root,counts):
            result=old(root,counts);(root/'file').write_bytes(b'changed!');return result
        with patch.object(r,'check_registry',side_effect=changed),patch.object(r,'publish',wraps=r.publish) as publish:
            with self.assertRaises(r.Refusal):r.restore(a)
            publish.assert_not_called()
        self.assertFalse(self.dest.exists())
    def test_registry_replaced_after_file_receipt_refuses_even_with_same_counts(self):
        a=self.prepare();old=r.check_files
        def changed(directory,name,root,*args,**kwargs):
            result=old(directory,name,root,*args,**kwargs)
            db=root/'index/catalog.sqlite'
            with closing(sqlite3.connect(db)) as c,c:c.execute("UPDATE records SET kind='remote'")
            return result
        with patch.object(r,'check_files',side_effect=changed),patch.object(r,'publish',wraps=r.publish) as publish:
            with self.assertRaises(r.Refusal):r.restore(a)
            publish.assert_not_called()
        self.assertFalse(self.dest.exists())
    def test_combined_receipts_publish_same_stage(self):
        a=self.prepare();result=r.restore(a)
        self.assertEqual(result['registry']['total'],1);self.assertTrue(result['complete_regular_files']);self.assertTrue(result['registry_file_receipts_stage_rebound'])
        self.assertEqual((self.dest/'file').read_bytes(),b'original')
