"""Absent catalog must not bypass the search input contract."""
import contextlib,io,pathlib,tempfile,types,unittest
from unittest.mock import patch
import pocket
class FallbackSearch(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.db=pathlib.Path(t.name)/'absent.sqlite'
    def run_search(self,query,kind,limit):
        a=types.SimpleNamespace(cmd='search',query=query,kind=kind,limit=limit)
        with patch.object(pocket,'DB',self.db),patch.object(pocket,'parse',return_value=a),patch.object(pocket.core,'manifest',return_value={'tools':[{'id':'ultra.fixture','title':'Fixture'}]}) as manifest,contextlib.redirect_stdout(io.StringIO()) as out:
            self.last_manifest=manifest
            result=pocket.main()
            return result,out.getvalue(),manifest.call_count
    def test_invalid_filter_refuses_before_local_discovery(self):
        for kind in ('','\x00','é'*2049,False):
            with self.subTest(kind=str(kind)[:16]):
                with self.assertRaises(pocket.Refusal) as err:self.run_search('fixture',kind,10)
                self.assertEqual(err.exception.code,'INPUT_INVALID');self.last_manifest.assert_not_called()
    def test_invalid_query_and_limit_refuse(self):
        for q,k,n,code in [('é'*2049,None,10,'INPUT_INVALID'),('fixture',None,True,'INVALID_LIMIT'),('fixture',None,0,'INVALID_LIMIT')]:
            with self.subTest(code=code):
                with self.assertRaises(pocket.Refusal) as err:self.run_search(q,k,n)
                self.assertEqual(err.exception.code,code);self.last_manifest.assert_not_called()
    def test_valid_local_search_and_unknown_filter(self):
        self.assertIn('ultra.fixture',self.run_search('fixture','local',10)[1])
        self.assertEqual(self.run_search('fixture','unrecognized',10)[1].strip(),'[]')
