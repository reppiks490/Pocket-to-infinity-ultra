import json,subprocess,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
PING=b'{"jsonrpc":"2.0","id":2,"method":"ping"}'
BAD=[
 b'{"jsonrpc":"2.0","id":1,"method":"ping","method":"tools/list"}',
 b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":1,"\\u0078":2}}',
 b'{"jsonrpc":"1.0","id":1,"method":"ping"}',
 b'{"jsonrpc":"2.0","id":[],"method":"ping"}',
 b'{"jsonrpc":"2.0","id":1,"method":"ping","params":[]}',
 b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":NaN}}',
 b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":1e400}}',
 b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":'+b'['*70+b'0'+b']'*70+b'}}',
 b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":"\xff"}}',
 b' '*262145+PING,
]
class BoundaryTests(unittest.TestCase):
    def process(self,payload):
        p=subprocess.run([sys.executable,"mcp_stdio.py"],input=payload,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=HERE,timeout=10)
        self.assertEqual(p.returncode,0,p.stderr);return [json.loads(x) for x in p.stdout.splitlines()]
    def test_refuse_and_recover(self):
        for i,bad in enumerate(BAD):
            with self.subTest(case=i):
                r=self.process(bad+b"\n"+PING+b"\n")
                self.assertEqual(len(r),2)
                self.assertIn("error",r[0])
                self.assertIsNone(r[0]["id"])
                self.assertEqual(r[1]["result"],{})
                self.assertEqual(r[1]["id"],2)
    def test_valid_local_execution(self):
        request={"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"pocket_execute","arguments":{"route":"math.summary","arguments":{"values":[1,3]},"mode":"execute"}}}
        r=self.process(json.dumps(request).encode()+b"\n")[0]
        self.assertEqual(json.loads(r["result"]["content"][0]["text"])["result"]["mean"],2)
    def test_valid_object_keys_and_unicode(self):
        request={"jsonrpc":"2.0","id":"x","method":"ping","params":{"a":{"x":'say "x" }'}, "b":{"x":"é"}}}
        self.assertEqual(self.process(json.dumps(request,ensure_ascii=False).encode()+b"\n")[0]["result"],{})

class PathTests(unittest.TestCase):
    def test_unsafe_url_refused_before_provider(self):
        from pocket_executor import Executor
        e=Executor()
        for uri in (
            "https://api.openai.com/v1/../private",
            "https://api.openai.com/v1/%2e%2e/private",
            "https://api.openai.com/v1/a%2fb",
            "https://api.openai.com/v1/%252e%252e/private",
            "https://api.openai.com:443/v1/models",
            "https://api.openai.com/v1/mo\tdels",
            "https://api.openai.com/v1/%XX",
        ):
            with self.subTest(uri=uri):
                r=e.run("openai.get_openapi_spec",{"url":uri})
                self.assertEqual(r["status"],"REFUSED")
                self.assertFalse(r["attempted"])
    def test_safe_path(self):
        from pocket_executor import Executor
        r=Executor().run("openai.get_openapi_spec",{"url":"https://api.openai.com/v1/models"})
        self.assertEqual(r["status"],"READY_TO_TEST")

class ExtraBoundaryTests(BoundaryTests):
    def test_unicode_and_notifications(self):
        for frame in (b'\xef\xbb\xbf'+PING,b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":"\\ud800"}}',b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"\\udfff":1}}'):
            with self.subTest(frame=frame):self.assertIn("error",self.process(frame+b"\n")[0])
        ok=b'{"jsonrpc":"2.0","id":1,"method":"ping","params":{"x":"\\ud83d\\ude00"}}'
        self.assertEqual(self.process(ok+b"\n")[0]["result"],{})
        notice=b'{"jsonrpc":"2.0","method":"tools/call","params":{"name":"pocket_execute","arguments":{"route":"math.summary","arguments":{"values":[2]},"mode":"execute"}}}'
        self.assertEqual(self.process(notice+b"\n"+PING+b"\n"),[{"jsonrpc":"2.0","id":2,"result":{}}])
    def test_encoded_query_and_fragment_refused(self):
        from pocket_executor import Executor
        for uri in ("https://api.openai.com/v1/a%3fb","https://api.openai.com/v1/a%23b"):
            r=Executor().run("openai.get_openapi_spec",{"url":uri})
            self.assertEqual(r["status"],"REFUSED");self.assertFalse(r["attempted"])
