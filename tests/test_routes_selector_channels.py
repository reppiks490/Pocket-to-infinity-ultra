"""Declared route rows disclose structurally plausible CLI selector channels."""
from contextlib import closing,redirect_stdout
import io,json,sqlite3,types,unittest
from unittest.mock import patch
import pocket
import test_route_contracts as f
class RouteSelectorChannels(unittest.TestCase):
    setUp=f.RouteContracts.setUp
    def list(self):
        a=types.SimpleNamespace(cmd='routes-list',kind='remote',invocable=True,limit=100)
        with patch.object(pocket,'DB',self.db),patch.object(pocket,'parse',return_value=a),patch.object(pocket.activation,'inspect')as inspect,patch.object(pocket,'mcp_call')as bridge,redirect_stdout(io.StringIO())as out:
            self.assertEqual(pocket.main(),0);inspect.assert_not_called();bridge.assert_not_called();return {r['idx']:r['selector_evidence']for r in json.loads(out.getvalue())}
    def insert(self,idx,name,status):
        with closing(sqlite3.connect(self.db))as c,c:
            c.execute("INSERT INTO records VALUES(?,'remote',?)",(idx,name));c.execute("INSERT INTO invoke_registry VALUES(?,'remote',?,?,'','','')",(idx,name,status))
    def test_host_reserved_namespace_is_not_bound_addressable(self):
        self.insert(20,'ultra.fixture','public_api_no_key');self.insert(21,'21','public_api_no_key');self.insert(22,'host.unique','public_api_no_key')
        rows=self.list();self.assertFalse(rows[20]['bound_name_selector']);self.assertFalse(rows[20]['numeric_smoke_selector']);self.assertTrue(rows[21]['bound_name_selector']);self.assertTrue(rows[22]['bound_name_selector'])
    def test_active_numeric_and_literal_channels_distinct(self):
        self.insert(10**18,'unique.longid','invocable_now');self.insert(10**18+1,'ultra.reserved','invocable_now');self.insert(24,'24','invocable_now')
        rows=self.list();self.assertFalse(rows[10**18]['numeric_smoke_selector']);self.assertTrue(rows[10**18]['literal_smoke_selector']);self.assertFalse(rows[10**18+1]['literal_smoke_selector']);self.assertFalse(rows[10**18+1]['bound_name_selector']);self.assertTrue(rows[24]['numeric_smoke_selector']);self.assertFalse(rows[24]['literal_smoke_selector']);self.assertTrue(rows[24]['bound_name_selector'])
    def test_other_kind_collision_does_not_hide_numeric_smoke_candidate(self):
        with closing(sqlite3.connect(self.db))as c,c:c.execute("INSERT INTO records VALUES(30,'reference','fixture-ok')")
        r=self.list()[3];self.assertTrue(r['numeric_smoke_selector']);self.assertFalse(r['literal_smoke_selector']);self.assertFalse(r['bound_name_selector']);self.assertFalse(r['execution_authorized']);self.assertFalse(r['runtime_verified'])
