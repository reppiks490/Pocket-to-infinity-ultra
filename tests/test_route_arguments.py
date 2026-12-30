"""Legacy route guard from 3083803, adapted for the isolated MCP exchange."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pocket


class RouteArguments(unittest.TestCase):
    def invoke(self,raw):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            (root/"app").mkdir()
            (root/"app/MCPLaunch.py").touch()
            reply = dict(route="fixture-route",mode="plan",status="READY_TO_TEST",attempted=False,
                         paid_call_authorized=False,trading_authorized=False,production_write_authorized=False)
            argv=["pocket.py","execute","fixture-route",raw,"--plan"]
            with patch.object(sys,"argv",argv),patch.object(pocket,"ROOT",root),\
                 contextlib.redirect_stdout(io.StringIO()) as out,\
                 patch.object(pocket,"exchange",return_value=[reply]) as mock:
                code=pocket.main()
                self.assertIn("status",json.loads(out.getvalue()))
            return code,mock.call_count,mock.call_args

    def test_object_only(self):
        code,calls,call=self.invoke('{"x":1}')
        self.assertEqual((code,calls),(0,1))
        self.assertEqual(call.args[1],[("pocket_execute",{"route":"fixture-route","arguments":{"x":1},"mode":"plan"})])

    def test_non_object_refused(self):
        for raw in ("[]","null","42","true",'"text"'):
            with self.subTest(raw=raw):
                self.assertEqual(self.invoke(raw)[:2],(2,0))

    def test_malformed_refused(self):
        for raw in ('{','{"x":1,"x":2}','{"x":NaN}','{"x":1e309}'):
            self.assertEqual(self.invoke(raw)[:2],(2,0))

    def test_refuse_before_optional_zip_access(self):
        with patch.object(pocket, "Portable",side_effect=AssertionError):
            with self.assertRaises(pocket.UsageError):
                pocket.dispatch(type("Args",(),dict(cmd="execute",route="fixture-route",node=None,arguments="[1]",portable="unused")))


if __name__=="__main__":
    unittest.main()
