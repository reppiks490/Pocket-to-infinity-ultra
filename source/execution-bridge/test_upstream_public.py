import unittest
from upstream_public import PINS,execute,validate
from pocket_executor import Executor,ProviderError,Refused
class Fixture:
 def __init__(self,k,mode="ok"):self.k=k;self.mode=mode;self.calls=[]
 def initialize(self):pass
 def list_tools(self):return [{"name":p["name"],"inputSchema":p["schema"] if self.mode!="drift" else {"type":"object"},"annotations":{"readOnlyHint":self.mode!="write"}} for p in PINS.values() if p["provider"]==self.k]
 def call_tool(self,n,a):self.calls.append((n,a));return {"content":[{"type":"text","text":"fixture"}]}
CASES={"openai.search_docs":{"query":"MCP","limit":2},"openai.list_docs":{"limit":2},"openai.fetch_doc":{"url":"https://developers.openai.com/learn/docs-mcp"},"openai.list_api_endpoints":{},"openai.get_openapi_spec":{"url":"https://api.openai.com/v1/responses"},"microsoft.search_docs":{"query":"Azure"},"microsoft.fetch_doc":{"url":"https://learn.microsoft.com/en-us/azure"},"microsoft.search_code":{"query":"Azure","language":"python"},"context7.resolve_library":{"libraryName":"React","query":"hooks"},"context7.query_docs":{"libraryId":"/reactjs/react.dev","query":"hooks"}}
class Tests(unittest.TestCase):
 def test_direct(self):
  for n,a in CASES.items():
   with self.subTest(route=n):
    f=Fixture(PINS[n]["provider"]);r=execute(n,validate(n,a),lambda _:f);self.assertEqual(r["upstream_tool"],PINS[n]["name"]);self.assertEqual(len(f.calls),1)
    self.assertEqual(Executor().run(n,a,"plan")["status"],"READY_TO_TEST")
 def test_drift(self):
  for mode in ("drift","write"):
   f=Fixture("openai",mode)
   with self.assertRaises(ProviderError):execute("openai.search_docs",{"query":"MCP"},lambda _:f)
   self.assertFalse(f.calls)
 def test_bad_url(self):
  for v in ("https://evil.example","https://developers.openai.com@evil.example","http://developers.openai.com","https://developers.openai.com/?token=x"):
   with self.assertRaises(Refused):validate("openai.fetch_doc",{"url":v})
 def test_unknown_field(self):
  with self.assertRaises(Refused):validate("context7.resolve_library",{"query":"x","libraryName":"React","token":"x"})
