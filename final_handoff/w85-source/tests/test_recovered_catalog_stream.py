import unittest,sqlite3,tempfile,pathlib
from contextlib import closing
from unittest.mock import patch
import pocket

class RecoveredCatalogStream(unittest.TestCase):
    def test_snapshot_and_lazy_iteration(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=pathlib.Path(tmp)/'s.sqlite'
            with closing(sqlite3.connect(path)) as db,db:
                db.execute('PRAGMA journal_mode=WAL')
                db.executescript('CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint); INSERT INTO records VALUES(1,"local","one"),(2,"local","two"); INSERT INTO invoke_registry VALUES(1,"local","one","","metadata_only",""),(2,"local","two","","metadata_only","");')
            with patch.object(pocket,'DB',path):
                obj=pocket.catalog_counts_and_refs()
                self.assertTrue(hasattr(obj,'__enter__'),'snapshot result was eagerly materialized')
                with obj as (counts,refs,matched,health):
                    self.assertEqual(counts,{'local':2})
                    self.assertFalse(isinstance(refs,list))
                    first=next(refs)
                    with closing(sqlite3.connect(path)) as writer,writer:
                        writer.execute('UPDATE invoke_registry SET name="changed" WHERE idx=2')
                    remainder=list(refs)
                    self.assertEqual({first['name'],remainder[0]['name']},{'one','two'})
                    self.assertEqual(matched,{1,2})
    def test_inventory_normal_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=pathlib.Path(tmp)/'s.sqlite'
            with closing(sqlite3.connect(path)) as db,db:
                db.executescript('CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint); INSERT INTO records VALUES(1,"local","one"); INSERT INTO invoke_registry VALUES(1,"local","one","","metadata_only","");')
            with patch.object(pocket,'DB',path),patch.object(pocket.core,'manifest',return_value={'tools':[],'digest':'x'}),patch.object(pocket.core,'node_runtime',return_value=None):
                result=pocket.inventory()
            self.assertEqual((result['catalog_status'],result['registry']['rows'],result['registry']['identity_matched_rows']),('ready',1,1))
