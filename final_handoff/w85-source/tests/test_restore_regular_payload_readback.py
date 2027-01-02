"""Unlinked original archive payloads must be rebound before publication."""
from contextlib import closing
from unittest.mock import patch
import os,sqlite3,tarfile,unittest
import restore as r
import test_restore_root_identity as f
class RegularPayloadReadback(unittest.TestCase):
    setUp=f.RootIdentity.setUp
    pack=f.RootIdentity.pack
    package=f.RootIdentity.package
    write_lines=f.RootIdentity.write_lines
    args=f.RootIdentity.args
    def make_body(self):
        db=self.root/'source.sqlite';db.unlink(missing_ok=True)
        with closing(sqlite3.connect(db))as c,c:c.executescript("CREATE TABLE records(idx,kind);INSERT INTO records VALUES(1,'local')")
        self.pack(('index/catalog.sqlite',db.read_bytes()),('ordinary',b'original'),('empty',b''),('alias',(tarfile.LNKTYPE,'ordinary')))
    def test_unlinked_same_inode_mutation_before_publish(self):
        db=self.root/'source.sqlite';db.unlink(missing_ok=True)
        with closing(sqlite3.connect(db))as c,c:c.executescript("CREATE TABLE records(idx,kind);INSERT INTO records VALUES(1,'local')")
        self.pack(('index/catalog.sqlite',db.read_bytes()),('ordinary',b'original'))
        old=r.check_registry
        def mutate(root,counts):
            result=old(root,counts);p=root/'ordinary';st=p.stat();p.write_bytes(b'changed!');os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns));self.assertEqual(p.stat().st_ino,st.st_ino);return result
        with patch.object(r,'check_registry',side_effect=mutate),patch.object(r,'publish',wraps=r.publish)as publish:
            with self.assertRaisesRegex(r.Refusal,'regular payload changed'):r.restore(self.args(expect=1))
            publish.assert_not_called()
        self.assertFalse(self.dest.exists())
    def test_original_inode_or_mode_replacement_refused(self):
        for mode in ('replace','chmod'):
            with self.subTest(mode=mode):
                self.make_body();old=r.check_registry
                def mutate(root,counts):
                    result=old(root,counts);p=root/'empty'
                    if mode=='replace':q=root/'other';q.write_bytes(b'');q.chmod(p.stat().st_mode&0o777);q.replace(p)
                    else:p.chmod(0o600 if p.stat().st_mode&0o777==0o700 else 0o700)
                    return result
                with patch.object(r,'check_registry',side_effect=mutate),patch.object(r,'publish',wraps=r.publish)as publish:
                    with self.assertRaisesRegex(r.Refusal,'regular payload changed'):r.restore(self.args(expect=1))
                    publish.assert_not_called()
                self.assertFalse(self.dest.exists())
    def test_all_original_regular_payloads_including_empty_file(self):
        self.make_body();x=r.restore(self.args(expect=1));self.assertEqual(x['regular_payload_stage_readbacks'],3);self.assertEqual(x['regular_payload_stage_bytes'],x['file_bytes']);self.assertEqual(x['link_stage_readbacks'],1);self.assertEqual((self.dest/'empty').read_bytes(),b'')
