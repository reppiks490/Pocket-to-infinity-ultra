import json,unittest
from mcp_http import MCPClient
from pocket_executor import ProviderError
class Transport:
    def __init__(self):self.calls=[];self.bad=False
    def post(self,request,headers):
        self.calls.append((request,headers))
        m=request["method"];p=request.get("params",{})
        if m=="notifications/initialized":return 202,{},""
        if m=="initialize":r={"protocolVersion":"2025-11-25","capabilities":{"tools":{}}}
        elif m=="tools/list":r={"tools":[{"name":"two"}]} if p.get("cursor")=="next" else {"tools":[{"name":"one"}],"nextCursor":"next"}
        elif m=="tools/call":r={"content":[{"type":"text","text":"ok"}]}
        else:r={}
        out={"jsonrpc":"2.0","id":"wrong" if self.bad else request["id"],"result":r}
        return 200,{"Content-Type":"application/json","Mcp-Session-Id":"fixture-session"},json.dumps(out)
class TestHTTP(unittest.TestCase):
    def test_initialize_list_call(self):
        t=Transport();c=MCPClient(t);c.initialize()
        self.assertEqual([x["name"] for x in c.list_tools()],["one","two"])
        self.assertEqual(c.call_tool("one",{})["content"][0]["text"],"ok")
        self.assertEqual(t.calls[-1][1]["Mcp-Session-Id"],"fixture-session")
        self.assertEqual(t.calls[-1][1]["Mcp-Name"],"one")
    def test_identity_mismatch(self):
        t=Transport();c=MCPClient(t);c.initialize();t.bad=True
        with self.assertRaises(ProviderError):c.list_tools()
    def test_sse(self):
        class SSE(Transport):
            def post(self,request,headers):
                status,h,body=super().post(request,headers)
                return (status,{**h,"Content-Type":"text/event-stream"},"data: "+body+"\n\n") if body else (status,h,body)
        c=MCPClient(SSE());c.initialize();self.assertEqual(len(c.list_tools()),2)
if __name__=="__main__":unittest.main()
