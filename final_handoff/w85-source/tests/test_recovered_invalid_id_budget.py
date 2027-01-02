import sqlite3,tempfile,pathlib,unittest
from contextlib import closing
from unittest.mock import patch
import pocket
class RecoveredInvalidIdBudget(unittest.TestCase):
    def test_invalid_id_storage_refused_before_identity_work(self):
        for col in ('records','invoke_registry'):
            with tempfile.TemporaryDirectory() as tmp:
                path=pathlib.Path(tmp)/'s.sqlite'
                with closing(sqlite3.connect(path)) as db,db:
                    db.executescript('CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint); INSERT INTO records VALUES(1,"local","one"); INSERT INTO invoke_registry VALUES(1,"local","one","","metadata_only","");')
                    db.execute(f'UPDATE {col} SET idx=?',('x'*4096,))
                with patch.object(pocket,'DB',path),patch.object(pocket,'CATALOG_MAX_INVALID_ID_WORK_BYTES',1024,create=True),patch.object(pocket.core,'manifest',return_value={'tools':[],'digest':'x'}),patch.object(pocket.core,'node_runtime',return_value=None):
                    r=pocket.inventory()
                self.assertEqual((r['catalog_status'],r['registry']),('invalid',None))
