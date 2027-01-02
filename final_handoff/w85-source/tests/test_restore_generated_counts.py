"""Registry count receipt must not derive ID/kind from generated columns."""
import pathlib,sqlite3,tempfile,unittest
from contextlib import closing
import restore as r
class RestoreStoredCounts(unittest.TestCase):
    def test_generated_id_or_kind_refuse(self):
        for field in ('idx','kind'):
            with self.subTest(field=field),tempfile.TemporaryDirectory() as folder:
                root=pathlib.Path(folder);(root/'index').mkdir();path=root/'index/catalog.sqlite'
                with closing(sqlite3.connect(path)) as db,db:
                    cols='idx GENERATED ALWAYS AS (raw),kind,raw' if field=='idx' else 'idx,kind GENERATED ALWAYS AS (raw),raw'
                    db.execute(f'CREATE TABLE records({cols})')
                    if field=='idx':db.execute("INSERT INTO records(kind,raw) VALUES('local',1)")
                    else:db.execute("INSERT INTO records(idx,raw) VALUES(1,'local')")
                with self.assertRaises(r.Refusal):r.check_registry(root,{'total':1,'local':1,'remote':0})
    def test_ordinary_identity_count_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            root=pathlib.Path(folder);(root/'index').mkdir();path=root/'index/catalog.sqlite'
            with closing(sqlite3.connect(path)) as db,db:db.executescript("CREATE TABLE records(idx,kind);INSERT INTO records VALUES(1,'local');")
            self.assertEqual(r.check_registry(root,{'total':1,'local':1,'remote':0}),{'total':1,'local':1,'remote':0})
