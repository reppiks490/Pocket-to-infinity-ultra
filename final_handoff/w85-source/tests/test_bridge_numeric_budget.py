"""Reject invalid nonfinite and oversized integer inputs before serialization."""
import pathlib,subprocess,tempfile,unittest
from unittest.mock import patch
import pocket
class BridgeNumericBudget(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name);self.app=self.root/"app";self.app.mkdir();(self.app/"MCPLaunch.py").write_text("# inert")
    def assert_early(self,value):
        with patch.object(pocket,"ROOT",self.root),patch.object(pocket,"APP",self.app),patch.object(pocket,"bounded_bridge") as launch,patch.object(pocket.json,"dumps",wraps=pocket.json.dumps) as encode:
            with self.assertRaises(pocket.Refusal) as e:pocket.mcp_call("fixture",{"value":value})
            self.assertEqual(e.exception.code,"INPUT_INVALID")
            encode.assert_not_called();launch.assert_not_called()
    def test_nonfinite_before_encoder(self):
        for value in (float("nan"),float("inf"),-float("inf")):
            with self.subTest(value=value):self.assert_early(value)
    def test_oversized_integer_before_encoder(self):
        for value in (10**4300,-(10**4300)):
            self.assert_early(value)
    def test_exact_boundary_and_large_safe_python_integer(self):
        pocket.validate_bridge_data({"value":10**4299})
        with self.assertRaises(ValueError):pocket.validate_bridge_data({"value":10**4300})
        self.assertEqual(pocket.strict_bridge_json(b'{"value":9007199254740993}'),{"value":9007199254740993})
