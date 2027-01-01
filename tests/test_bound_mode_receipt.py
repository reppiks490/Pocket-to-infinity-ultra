"""Explicit successful status must correspond to the requested mode."""
import contextlib,io,json,unittest
from unittest.mock import patch
import pocket
import test_route_contracts as f
class BoundModeReceipt(unittest.TestCase):
    setUp=f.RouteContracts.setUp
    def call(self,payload,run):
        with patch.object(pocket,'DB',self.db),patch.object(pocket,'mcp_call',return_value=payload) as bridge,contextlib.redirect_stdout(io.StringIO()) as out:
            try:code=pocket.bound('bound.fixture','{}',run)
            except pocket.Refusal as e:code=e.code
        bridge.assert_called_once_with('pocket_execute',{'route':'bound.fixture','arguments':{},'mode':'execute' if run else 'plan'})
        return code,json.loads(out.getvalue()) if out.getvalue() else None
    def test_known_plan_execution_contradictions_fail(self):
        for status,run in (('PLANNED',True),('SHAPE_CHECKED',True),('EXECUTED',False)):
            with self.subTest(status=status,run=run):self.assertEqual(self.call({'status':status},run),('BRIDGE_MODE_MISMATCH',None))
    def test_known_mode_success_and_legacy_payloads_retained(self):
        for status,run in (('PLANNED',False),('SHAPE_CHECKED',False),('EXECUTED',True),('future-data-label',True)):
            payload={'status':status};self.assertEqual(self.call(payload,run),(0,payload))
        for payload in ([{'data':1}],{'value':1}):
            for run in (False,True):self.assertEqual(self.call(payload,run),(0,payload))
