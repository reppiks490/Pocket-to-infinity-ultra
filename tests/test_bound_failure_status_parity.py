"""Known first-party failure statuses cannot be successful bound receipts."""
from contextlib import redirect_stdout
import io,json,unittest
from unittest.mock import patch
import pocket
import test_route_contracts as f
class BoundStatusParity(unittest.TestCase):
    setUp=f.RouteContracts.setUp
    def invoke(self,payload,run=False):
        with patch.object(pocket,'DB',self.db),patch.object(pocket,'mcp_call',return_value=payload)as fake,redirect_stdout(io.StringIO())as out:
            code=pocket.bound('bound.fixture','{}',run)
            fake.assert_called_once_with('pocket_execute',{'route':'bound.fixture','arguments':{},'mode':'execute' if run else 'plan'})
            return code,json.loads(out.getvalue())
    def test_known_failure_statuses_in_both_modes(self):
        for status in ('REFUSED','FAILED','UNBOUND','PARTIAL','STOPPED'):
            payload={'status':status,'fixture':True}
            for run in (False,True):
                with self.subTest(status=status,run=run):self.assertEqual(self.invoke(payload,run),(3,payload))
    def test_legacy_data_and_known_success_preserved(self):
        for payload in ({'status':'PLANNED'},{'value':1},{'status':'future-data-label'},[{'value':1}]):
            self.assertEqual(self.invoke(payload),(0,payload))
        p={'error':{'fixture':'synthetic'}};self.assertEqual(self.invoke(p),(3,p))
