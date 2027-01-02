"""Generated fields cannot silently become stored discovery evidence."""
from contextlib import closing
import sqlite3,types,unittest
from unittest.mock import patch
import pocket
import test_search_generated_identity as fixtures
class SearchMetadata(unittest.TestCase):
    setUp=fixtures.SearchGenerated.setUp
    stage=fixtures.SearchGenerated.stage
    search=fixtures.SearchGenerated.search
    def test_generated_metadata_refused(self):
        for i,(table,field,value) in enumerate((
          ('records','description','fixture'),('records','origin','fixture'),
          ('records','url','fixture'),('records','status','ready'),
          ('ref_install','class','fixture'),('ref_install','installed_status','declared'),
          ('invoke_registry','invoke_status','invocable_now'),
          ('invoke_registry','installed_path','fixture'),('invoke_registry','blocker','fixture'))):
            with self.subTest(table=table,field=field):
                p=self.stage(None); new=p.with_name(str(i)); p.rename(new); p=new
                with closing(sqlite3.connect(p)) as db,db:
                    db.execute(f'ALTER TABLE {table} RENAME COLUMN {field} TO stored_{field}')
                    db.execute(f'ALTER TABLE {table} ADD COLUMN {field} GENERATED ALWAYS AS (stored_{field})')
                    db.execute(f'UPDATE {table} SET stored_{field}=?',(value,))
                with self.assertRaises(pocket.Refusal) as err:self.search(p)
                self.assertEqual(err.exception.code,'CATALOG_QUERY_FAILED')
                p.unlink()
