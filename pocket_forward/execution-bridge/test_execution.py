import json, subprocess, sys, unittest
from pocket_executor import Executor, Refused, ProviderError, Route, digest
from mcp_dispatch import Grant,ApprovedMCPAdapter,validate_json
from mcp_stdio import reply

class Tests(unittest.TestCase):
    def setUp(self):
        self.calls=[]
        def fake(url,payload=None):
            self.calls.append((url,payload))
            return {"full_name":"reppiks490/Icarus","private":False}
        self.e=Executor(fake)
    def call(self,r,a,mode="execute"):return self.e.run(r,a,mode)
    def test_plan_no_call(self):
        self.assertEqual(self.call("github.repository",{"repo":"reppiks490/Icarus"},"plan")["status"],"READY_TO_TEST")
        self.assertEqual(self.calls,[])
    def test_real_bound(self):
        r=self.call("github.repository",{"repo":"reppiks490/Icarus"})
        self.assertEqual(r["status"],"EXECUTED");self.assertEqual(len(self.calls),1)
        self.assertEqual(r["result_sha256"],digest(r["result"]))
    def test_unknown(self):
        self.assertEqual(self.call("shell.exec",{})["status"],"UNBOUND");self.assertFalse(self.calls)
    def test_unknown_operation(self):
        self.assertEqual(self.call("github.repository",{"repo":"reppiks490/Icarus","operation":"write"})["status"],"REFUSED")
        self.assertFalse(self.calls)
    def test_url_injection(self):
        for s in ("https://internal/secret","a/../b","a/%2f","a/b?token=x"):
            self.assertEqual(self.call("github.repository",{"repo":s})["status"],"REFUSED")
        self.assertFalse(self.calls)
    def test_ref_injection(self):
        for s in ("../../private","main?x=1","main#secret"):
            self.assertEqual(self.call("github.commit",{"repo":"a/b","ref":s})["status"],"REFUSED")
    def test_math(self):
        self.assertEqual(self.call("math.summary",{"values":[1,2,3]})["result"]["mean"],2)
        self.assertFalse(self.calls)
    def test_bool_not_number(self):
        self.assertEqual(self.call("math.summary",{"values":[True]})["status"],"REFUSED")
    def test_nonfinite(self):
        self.assertEqual(self.call("math.summary",{"values":[float("inf")]})["status"],"REFUSED")
    def test_hash(self):
        self.assertEqual(self.call("math.sha256",{"text":"abc"})["result"]["sha256"],"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
    def test_provider_failure(self):
        def fail(*a):raise ProviderError("HTTP 429; no retry")
        r=Executor(fail).run("pocket.overview",{},"execute")
        self.assertEqual(r["status"],"PROVIDER_FAILED");self.assertTrue(r["attempted"])
    def test_provider_malformed(self):
        self.assertEqual(Executor(lambda *_:{}).run("github.repository",{"repo":"a/b"},"execute")["status"],"PROVIDER_FAILED")
    def test_private_rejected(self):
        self.assertEqual(Executor(lambda *_:{"full_name":"a/b","private":True}).run("github.repository",{"repo":"a/b"},"execute")["status"],"PROVIDER_FAILED")
    def test_get_validation(self):
        self.assertEqual(self.call("pocket.search",{"query":"Serena","limit":1000})["status"],"REFUSED")
    def test_schema_validation(self):
        schema={"type":"object","properties":{"n":{"type":"integer","minimum":0}},"required":["n"],"additionalProperties":False}
        self.assertEqual(validate_json({"n":1},schema),{"n":1})
        for a in ({"x":1},{"n":-1},{"n":True},{}):
            with self.assertRaises(Refused):validate_json(a,schema)
    def test_unsupported_schema(self):
        with self.assertRaises(Refused):validate_json("x",{"$ref":"https://untrusted.example/schema"})
    def test_live_mcp_binding(self):
        s={"type":"object","properties":{"n":{"type":"integer"}},"required":["n"],"additionalProperties":False}
        tools=[{"name":"get","inputSchema":s}]
        calls=[]
        ad=ApprovedMCPAdapter("fixture",lambda:tools,lambda name,a:calls.append((name,a)) or {"content":[{"type":"text","text":"ok"}]})
        g=Grant("fixture.get","fixture","get",digest(s),True)
        ex=Executor(approved_bindings=ad.bind([g]))
        self.assertEqual(ex.run("fixture.get",{"n":1},"execute")["status"],"EXECUTED")
        self.assertEqual(len(calls),1)
        tools[0]["inputSchema"]={"type":"object","properties":{}}
        self.assertEqual(ex.run("fixture.get",{"n":1},"execute")["status"],"REFUSED")
        self.assertEqual(len(calls),1)
    def test_unapproved_grant(self):
        s={"type":"object","properties":{}}
        ad=ApprovedMCPAdapter("fixture",lambda:[{"name":"get","inputSchema":s}],lambda *a:None)
        with self.assertRaises(Refused):ad.bind([Grant("fixture.get","fixture","get",digest(s),False)])
        with self.assertRaises(Refused):ad.bind([Grant("fixture.get","fixture","get","bad",True)])
    def test_mcp_provider_error_is_not_success(self):
        s={"type":"object","properties":{}}
        ad=ApprovedMCPAdapter("fixture",lambda:[{"name":"get","inputSchema":s}],lambda *a:{"isError":True,"content":[]})
        ex=Executor(approved_bindings=ad.bind([Grant("fixture.get","fixture","get",digest(s),True)]))
        self.assertEqual(ex.run("fixture.get",{},"execute")["status"],"PROVIDER_FAILED")
    def test_scale_3484_distinct_bindings(self):
        s={"type":"object","properties":{"n":{"type":"integer"}},"required":["n"]}
        sh=digest(s); n=3484
        tools=[{"name":f"tool_{i}","inputSchema":s} for i in range(n)]
        count=0
        def call(name,a):
            nonlocal count
            count+=1
            return {"structuredContent":{"tool":name,"n":a["n"]}}
        ad=ApprovedMCPAdapter("synthetic_fixture",lambda:tools,call)
        ex=Executor(approved_bindings=ad.bind([Grant(f"fixture.r{i}","synthetic_fixture",f"tool_{i}",sh,True) for i in range(n)]))
        for i in range(n):
            r=ex.run(f"fixture.r{i}",{"n":i},"execute")
            self.assertEqual(r["status"],"EXECUTED")
            self.assertEqual(r["result"]["structuredContent"]["tool"],f"tool_{i}")
            self.assertEqual(r["result"]["structuredContent"]["n"],i)
        self.assertEqual(count,n)
    def test_stdio_handshake_list_execute(self):
        req=[{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25"}},{"jsonrpc":"2.0","method":"notifications/initialized"},{"jsonrpc":"2.0","id":2,"method":"tools/list"},{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"pocket_execute","arguments":{"route":"math.summary","arguments":{"values":[3,5]},"mode":"execute"}}}]
        p=subprocess.run([sys.executable,"mcp_stdio.py"],input="\n".join(json.dumps(x) for x in req)+"\n",capture_output=True,text=True,check=True,timeout=10)
        res=[json.loads(x) for x in p.stdout.splitlines()]
        self.assertEqual(len(res),3)
        self.assertEqual(res[0]["result"]["protocolVersion"],"2025-11-25")
        self.assertEqual([t["name"] for t in res[1]["result"]["tools"]],["pocket_execution_routes","pocket_execute","pocket_task"])
        self.assertEqual(json.loads(res[2]["result"]["content"][0]["text"])["result"]["mean"],4)

if __name__=="__main__":unittest.main(verbosity=2)
