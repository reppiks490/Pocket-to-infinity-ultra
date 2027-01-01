"""Refuse oversized invocation projection before unrelated taxonomy/identity scans."""
import pathlib,sqlite3,tempfile,unittest
from contextlib import closing
from unittest.mock import patch
import pocket

class PayloadAdmissionOrder(unittest.TestCase):
    def fixture(self,blockers,budget):
        with tempfile.TemporaryDirectory() as tmp:
            path=pathlib.Path(tmp)/'fixture.sqlite'
            with closing(sqlite3.connect(path)) as db,db:
                db.executescript('CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint,blocker);')
                db.executemany('INSERT INTO records VALUES(?,?,?)',[(i,'local','fixture_'+str(i)) for i in range(1,101)])
                db.executemany("INSERT INTO invoke_registry VALUES(?,'local',?,'','invocable_now','[]',?)",[(i,'fixture_'+str(i),b) for i,b in enumerate(blockers,1)])
            trace=[];original=sqlite3.connect
            def connect(*a,**k):
                db=original(*a,**k);db.set_trace_callback(trace.append);return db
            before=path.read_bytes()
            with patch.object(pocket,'DB',path),patch.object(pocket,'CATALOG_MAX_INVOCATION_PAYLOAD_BYTES',budget),patch.object(pocket.sqlite3,'connect',side_effect=connect),patch.object(pocket.core,'manifest',return_value={'tools':[],'digest':'fixture'}),patch.object(pocket.core,'node_runtime',return_value=None),patch.object(pocket.activation,'inspect',return_value={'dir':'fixture'}) as inspect:
                result=pocket.inventory()
            self.assertEqual(before,path.read_bytes())
            return result,trace,inspect.call_count
    def test_oversized_projection_stops_before_identity_or_taxonomy(self):
        for blockers in (['é'*100],['x'*55,'x'*55]):
            with self.subTest(blockers=len(blockers)):
                r,trace,calls=self.fixture(blockers,128)
                self.assertEqual((r['catalog_status'],r['total'],calls),('invalid',None,0))
                self.assertFalse(any('GROUP BY kind' in s or 'CAST(kind AS BLOB)' in s or 'FROM records GROUP BY' in s for s in trace),trace)
                self.assertTrue(any('SELECT count(*),coalesce(sum(' in s and 'FROM invoke_registry LIMIT' in s for s in trace))
    def test_exact_budget_keeps_catalog_semantics(self):
        # idx=1, name=fixture_1, status=invocable_now, entrypoint=[].
        payload=1+len('fixture_1')+len('invocable_now')+2+len('é'.encode())
        r,trace,calls=self.fixture(['é'],payload)
        self.assertEqual((r['catalog_status'],r['total'],calls),('ready',100,1))
        self.assertTrue(any('GROUP BY kind' in s for s in trace))
