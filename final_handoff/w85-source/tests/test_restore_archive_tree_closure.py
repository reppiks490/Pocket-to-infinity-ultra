"""The archive-defined tree must be exact even without external sums."""
from contextlib import closing
from unittest.mock import patch
import sqlite3,tarfile,unittest
import restore as r
import test_restore_root_identity as f
class ArchiveTreeClosure(unittest.TestCase):
    setUp=f.RootIdentity.setUp
    pack=f.RootIdentity.pack
    package=f.RootIdentity.package
    write_lines=f.RootIdentity.write_lines
    args=f.RootIdentity.args
    def prepare(self):
        db=self.root/"source.sqlite";db.unlink(missing_ok=True)
        with closing(sqlite3.connect(db)) as c,c:c.executescript("CREATE TABLE records(idx,kind);INSERT INTO records VALUES(1,'local')")
        self.pack(("index/catalog.sqlite",db.read_bytes()),("nested/path/file",b"original"),("empty",(tarfile.DIRTYPE,"")),("alias",(tarfile.LNKTYPE,"nested/path/file")))
    def test_extra_file_or_directory_refused_without_manifest(self):
        for nested in (False,True):
            with self.subTest(nested=nested):
                self.prepare();original=r.check_registry
                def change(root,counts):
                    result=original(root,counts);p=(root/"nested"/"unlisted") if nested else root/"unlisted"
                    if nested:p.mkdir()
                    else:p.write_bytes(b"unexpected")
                    return result
                with patch.object(r,"check_registry",side_effect=change),patch.object(r,"publish",wraps=r.publish) as publish:
                    with self.assertRaisesRegex(r.Refusal,"archive tree"):r.restore(self.args(expect=1))
                    publish.assert_not_called()
                self.assertFalse(self.dest.exists())
    def test_empty_directory_removed_or_replaced_refused(self):
        for replace in (False,True):
            with self.subTest(replace=replace):
                self.prepare();original=r.check_registry
                def change(root,counts):
                    result=original(root,counts);p=root/"empty";p.rename(root.parent/"removed-concurrent")
                    if replace:p.mkdir()
                    return result
                with patch.object(r,"check_registry",side_effect=change),patch.object(r,"publish",wraps=r.publish) as publish:
                    with self.assertRaisesRegex(r.Refusal,"archive tree"):r.restore(self.args(expect=1))
                    publish.assert_not_called()
                self.assertFalse(self.dest.exists())
    def test_implicit_parents_explicit_empty_and_hardlink_count(self):
        self.prepare();result=r.restore(self.args(expect=1))
        self.assertEqual(result["archive_tree_path_count"],7)
        self.assertEqual(result["archive_tree_path_stage_readbacks"],7)
        self.assertTrue((self.dest/"empty").is_dir())
