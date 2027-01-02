"""Legacy route arguments must not silently lose decimal identity in transit."""
import contextlib
import io
import json
import pathlib
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

class BoundDecimalIdentity(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=pathlib.Path(tmp.name)
        self.app=self.root/"app";self.app.mkdir()
        (self.app/"MCPLaunch.py").write_text("# inert")

    def call(self,raw,*,run=False,stdin=None):
        with patch.object(pocket,"DB",self.root/"absent.sqlite"),patch.object(pocket,"APP",self.app),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,patch.object(pocket.sys,"stdin",types.SimpleNamespace(buffer=io.BytesIO(stdin or b""))),contextlib.redirect_stdout(io.StringIO()) as out:
            try:
                code=pocket.bound("fixture.read",raw,run)
            except pocket.Refusal as exc:
                return exc.code,bridge.call_count,None
            return code,bridge.call_count,bridge.call_args.args[1]["arguments"] if bridge.called else None

    def test_lossy_literals_refuse_before_mock_bridge_both_modes(self):
        for n in ("1e-999","-1e-999","1.0000000000000001","9007199254740993.0"):
            for run in (False,True):
                with self.subTest(n=n,run=run):
                    self.assertEqual(self.call('{"nested":{"x":'+n+'}}',run=run),("INPUT_INVALID",0,None))
    def test_stdin_loss_refuses_without_dispatch(self):
        self.assertEqual(self.call("-",stdin=b'{"x":1e-999}'),("INPUT_INVALID",0,None))
    def test_positive_small_exact_and_ordinary_approximate_offline_path_unchanged(self):
        code,n,args=self.call('{"small":1e-100,"ordinary":0.1,"whole":1.00,"signed":-0.0}')
        self.assertEqual((code,n),(0,1))
        self.assertEqual(json.dumps(args),json.dumps({"small":1e-100,"ordinary":0.1,"whole":1.0,"signed":-0.0}))
        self.assertEqual(pocket.core.read_json('{"x":1e-999}'),{"x":0.0})
        with patch.object(pocket.core,"local",return_value=0) as offline:
            self.assertEqual(pocket.bound("ultra.fixture",'{"x":1e-999}',False),0)
            offline.assert_called_once_with("offline.call",{"id":"ultra.fixture","args":{"x":0.0},"mode":"plan"})
