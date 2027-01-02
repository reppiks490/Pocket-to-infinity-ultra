"""Link readback receipts must bind final stage after other verification steps."""
from contextlib import closing
from unittest.mock import patch
import sqlite3,tarfile,unittest,os
import restore as r
import test_restore_root_identity as f
class LinkFinalBinding(unittest.TestCase):
    setUp=f.RootIdentity.setUp
    package=f.RootIdentity.package
    pack=f.RootIdentity.pack
    write_lines=f.RootIdentity.write_lines
    args=f.RootIdentity.args
    def prepare(self):
        db=self.root/'source.sqlite'
        with closing(sqlite3.connect(db))as c,c:c.executescript("CREATE TABLE records(idx,kind);INSERT INTO records VALUES(1,'local')")
        self.pack(('index/catalog.sqlite',db.read_bytes()),('first',b'original'),('other',b'other'),('symbolic',(tarfile.SYMTYPE,'first')),('hard',(tarfile.LNKTYPE,'first')))
        return self.args(expect=1)
    def mutate(self,mode):
        a=self.prepare();old=r.check_registry
        def changed(root,counts):
            out=old(root,counts)
            if mode=='symlink':(root/'symbolic').unlink();(root/'symbolic').symlink_to('other')
            else:(root/'hard').unlink();(root/'hard').write_bytes(b'original')
            return out
        with patch.object(r,'check_registry',side_effect=changed),patch.object(r,'publish',wraps=r.publish)as publish:
            with self.assertRaises(r.Refusal):r.restore(a)
            publish.assert_not_called()
        self.assertFalse(self.dest.exists())
    def test_mutated_symlink_target_refuses(self):self.mutate('symlink')
    def test_identical_bytes_but_split_hardlink_refuses(self):self.mutate('hardlink')
    def test_unchanged_final_link_receipt(self):
        rcp=r.restore(self.prepare());self.assertEqual(rcp['links'],2);self.assertEqual(rcp['link_stage_readbacks'],2);self.assertEqual(os.readlink(self.dest/'symbolic'),'first');self.assertEqual((self.dest/'first').stat().st_ino,(self.dest/'hard').stat().st_ino)
