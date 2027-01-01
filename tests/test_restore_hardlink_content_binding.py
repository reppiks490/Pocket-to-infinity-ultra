"""Hardlink inode identity must not certify modified original payload bytes."""
from contextlib import closing
from unittest.mock import patch
import sqlite3,tarfile,unittest,os
import restore as r
import test_restore_root_identity as f
class HardlinkContentBinding(unittest.TestCase):
    setUp=f.RootIdentity.setUp
    package=f.RootIdentity.package
    pack=f.RootIdentity.pack
    write_lines=f.RootIdentity.write_lines
    args=f.RootIdentity.args
    def prepare(self):
        db=self.root/'source.sqlite'
        with closing(sqlite3.connect(db))as c,c:c.executescript("CREATE TABLE records(idx,kind);INSERT INTO records VALUES(1,'local')")
        self.pack(('index/catalog.sqlite',db.read_bytes()),('first',b'original'),('hard',(tarfile.LNKTYPE,'first')),('hard2',(tarfile.LNKTYPE,'hard')))
        return self.args(expect=1)
    def test_same_inode_same_size_mutation_refuses_before_publish(self):
        a=self.prepare();old=r.check_registry
        def changed(root,counts):
            out=old(root,counts);p=root/'first';before=p.stat()
            (root/'hard').write_bytes(b'changed!');os.utime(p,ns=(before.st_atime_ns,before.st_mtime_ns))
            self.assertEqual(p.stat().st_ino,before.st_ino);self.assertEqual(p.stat().st_size,before.st_size)
            return out
        with patch.object(r,'check_registry',side_effect=changed),patch.object(r,'publish',wraps=r.publish)as publish:
            with self.assertRaises(r.Refusal):r.restore(a)
            publish.assert_not_called()
        self.assertFalse(self.dest.exists())
    def test_unchanged_chained_hardlink_single_digest(self):
        x=r.restore(self.prepare());self.assertEqual(x['status'],'RESTORED_QUARANTINED')
        self.assertEqual(x['link_stage_readbacks'],2)
        self.assertEqual(len({(self.dest/p).stat().st_ino for p in ('first','hard','hard2')}),1)
        self.assertEqual((self.dest/'hard2').read_bytes(),b'original')
    def test_distinct_linked_inode_budget_not_alias_count(self):
        import io,tempfile,pathlib
        from test_restore import tar_bytes
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryFile('w+t') as links,tempfile.TemporaryFile('w+t')as receipt:
            root=pathlib.Path(tmp)/'body';root.mkdir()
            raw=tar_bytes([('first',b'original'),('hard',(tarfile.LNKTYPE,'first')),('hard2',(tarfile.LNKTYPE,'hard'))])
            x=r.unpack(io.BytesIO(raw),root,links,1024,10,receipt)
            self.assertEqual(r.verify_link_receipts(root,receipt,x['links'],8),2)
            with self.assertRaises(r.Refusal)as e:r.verify_link_receipts(root,receipt,x['links'],7)
            self.assertIn('budget',str(e.exception))
