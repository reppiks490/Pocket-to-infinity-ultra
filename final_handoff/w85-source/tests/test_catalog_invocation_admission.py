"""Refuse excess invocation rows before scanning aggregate identity bytes."""
from contextlib import closing
import pathlib,sqlite3,tempfile,unittest
from unittest.mock import patch
import pocket

class InvocationAdmission(unittest.TestCase):
    def fixture(self,n,limit):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/'catalog.sqlite'; connect=sqlite3.connect
            with closing(connect(p)) as db,db:
                db.executescript('CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint); INSERT INTO records VALUES(1,"local","x");')
                db.executemany('INSERT INTO invoke_registry VALUES(?,?,?,"","metadata_only","")',[(i,'local','x') for i in range(n)])
            before=p.read_bytes();sql=[]
            def reader(*a,**kw):
                db=connect(*a,**kw);db.set_trace_callback(sql.append);return db
            with patch.object(pocket,'DB',p),patch.object(pocket,'CATALOG_MAX_INVOCATION_ROWS',limit),patch.object(pocket.sqlite3,'connect',side_effect=reader),patch.object(pocket.core,'manifest',return_value={'tools':[],'digest':'fixture'}),patch.object(pocket.core,'node_runtime',return_value=None):
                r=pocket.inventory()
            self.assertEqual(before,p.read_bytes())
            return r,sql
    def test_excess_refused_before_identity_aggregate_and_taxonomy(self):
        r,sql=self.fixture(65,64)
        self.assertEqual((r['catalog_status'],r['total']),('invalid',None))
        self.assertFalse(any('sum(coalesce(length(CAST(kind AS BLOB))' in q for q in sql),sql)
        self.assertFalse(any('GROUP BY kind' in q for q in sql),sql)
    def test_exact_cap_still_observes_all_rows(self):
        r,sql=self.fixture(64,64)
        self.assertEqual((r['catalog_status'],r['registry']['rows']),('ready',64))
        self.assertTrue(any('sum(coalesce(length(CAST(kind AS BLOB))' in q for q in sql))
