import importlib.util, pathlib, unittest, contextlib, io, sys
from unittest.mock import patch
spec=importlib.util.spec_from_file_location("pocket_under_test",pathlib.Path(__file__).resolve().parents[1]/"pocket.py")
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
class RouteArguments(unittest.TestCase):
    def invoke(self,raw):
        with patch.object(sys,"argv",["pocket.py","execute","fixture-route",raw,"--plan"]),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()),patch.object(m,"mcp_call",return_value={"fixture":"ok"}) as fake:
            try: m.main()
            except SystemExit as e: return e.code,fake.call_count,None
            return 0,fake.call_count,fake.call_args
    def test_object_only(self):
        code,calls,args=self.invoke('{"x":1}')
        self.assertEqual((code,calls),(0,1))
        self.assertEqual(args.args,("pocket_execute",{"route":"fixture-route","arguments":{"x":1},"mode":"plan"}))
    def test_non_object_refused(self):
        for raw in ("[]","null","42","true",'"text"'):
            with self.subTest(raw=raw):
                self.assertEqual(self.invoke(raw)[:2],(2,0))
    def test_malformed_refused(self):
        self.assertEqual(self.invoke("{")[:2],(2,0))
if __name__=="__main__": unittest.main()
