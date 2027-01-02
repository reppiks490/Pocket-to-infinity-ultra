"""Known invalid taxonomy refuses before unrelated invocation materialization/join."""
import pathlib,sqlite3,tempfile,unittest
from contextlib import closing
from unittest.mock import patch
import pocket
class TaxonomyEarlyRefusal(unittest.TestCase):
    def call(self,kind):
        with tempfile.TemporaryDirectory() as tmp:
            path=pathlib.Path(tmp)/'fixture.sqlite'
            with closing(sqlite3.connect(path)) as db,db:
                db.executescript('CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint);')
                db.execute("INSERT INTO records VALUES(1,?,'one')",(kind,))
                db.execute("INSERT INTO invoke_registry VALUES(1,?,'one','','metadata_only','')",(kind,))
            before=path.read_bytes();trace=[];original=sqlite3.connect
            def connect(*args,**kw):
                db=original(*args,**kw);db.set_trace_callback(trace.append);return db
            with patch.object(pocket,'DB',path),patch.object(pocket.sqlite3,'connect',side_effect=connect),patch.object(pocket.core,'manifest',return_value={'tools':[],'digest':'fixture'}),patch.object(pocket.core,'node_runtime',return_value=None),patch.object(pocket.activation,'inspect')as inspect:
                receipt=pocket.inventory()
            inspect.assert_not_called();self.assertEqual(path.read_bytes(),before)
            return receipt,trace
    def test_invalid_taxonomy_stops_before_references_and_match(self):
        for kind in ('offline','registry','total','',None,b'local','local\0alias'):
            with self.subTest(kind=kind):
                r,q=self.call(kind)
                self.assertEqual((r['catalog_status'],r['total'],r['registry']),('invalid',None,None))
                self.assertFalse(any(s.startswith('SELECT idx,name,installed_path,invoke_status,entrypoint FROM invoke_registry') or 'WITH r AS (' in s for s in q))
    def test_exact_literal_taxonomy_positive(self):
        for kind in ('local','remote','LOCAL','reference','é'):
            r,q=self.call(kind)
            self.assertEqual((r['catalog_status'],r['total'],r[kind]),('ready',1,1))
            self.assertTrue(any(s.startswith('SELECT idx,name,installed_path,invoke_status,entrypoint FROM invoke_registry') for s in q))
