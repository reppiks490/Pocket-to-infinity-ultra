import unittest,json
from pocket_executor import ProviderError
from mcp_http import MCPClient
from upstream_public import execute,PINS
ROUTE='aws.list_regions';PIN=PINS[ROUTE]
class Fake:
 def __init__(self,case='ok',sse=False):self.case=case;self.sse=sse;self.calls=[];self.closed=0
 def close(self):self.closed+=1
 def post(self,req,headers):
  m=req['method'];self.calls.append(m)
  if m=='notifications/initialized':return 202,{},''
  if m=='initialize':r={'protocolVersion':'2025-11-25','capabilities':{'tools':{}}}
  elif m=='tools/list':r={'tools':[{'name':PIN['name'],'inputSchema':PIN['schema'],'annotations':{'readOnlyHint':True}}]}
  else:r={'content':[{'type':'text','text':'valid café 😀'}]}
  raw=json.dumps({'jsonrpc':'2.0','id':req['id'],'result':r},ensure_ascii=False)
  if m=='tools/list' and self.case=='duplicate_grant':raw=raw.replace('"readOnlyHint": true','"readOnlyHint": false,"readOnlyHint": true')
  if m=='tools/call':
   if self.case=='duplicate':raw=raw.replace('"content":','"isError":true,"isError":false,"content":')
   if self.case=='escaped_duplicate':raw=raw.replace('"content":','"isError":true,"\\u0069sError":false,"content":')
   if self.case=='overflow':raw=raw.replace('"content":','"ignored":1e400,"content":')
   if self.case=='surrogate':raw=raw.replace('"content":','"ignored":"\\ud800","content":')
   if self.case=='deep':raw=raw.replace('"content":','"ignored":'+'['*65+'0'+']'*65+',"content":')
   if self.case=='wide':raw=raw.replace('"content":','"ignored":['+'0,'*262144+'0],"content":')
   if self.case=='ambiguous':raw=raw[:-1]+',"error":null}'
   if self.case=='result_array':raw=json.dumps({'jsonrpc':'2.0','id':req['id'],'result':[]})
   if self.case=='invalid_utf8':raw=raw.replace('valid café 😀','\ud800')
  if self.sse:
   raw=': fixture\n\ndata: '+raw+'\n\n'
   if m=='tools/call' and self.case=='event_flood':raw='data: {"jsonrpc":"2.0","method":"notifications/progress"}\n\n'*1025+raw
  return 200,{'Content-Type':'text/event-stream' if self.sse else 'application/json','Mcp-Session-Id':'fixture'},raw
class Boundary(unittest.TestCase):
 def test_valid(self):
  for sse in (False,True):
   t=Fake(sse=sse);r=execute(ROUTE,{},lambda _:MCPClient(t));self.assertEqual(r['content'][0]['text'],'valid café 😀');self.assertEqual(len(t.calls),4)
 def test_reject_ambiguous_and_excessive(self):
  for sse in (False,True):
   for case in ('duplicate','escaped_duplicate','duplicate_grant','overflow','surrogate','deep','wide','ambiguous','result_array','invalid_utf8')+(('event_flood',) if sse else ()):
    with self.subTest(sse=sse,case=case):
     t=Fake(case,sse);c=MCPClient(t)
     with self.assertRaises(ProviderError):execute(ROUTE,{},lambda _:c)
     self.assertIsNone(c.version);self.assertIsNone(c.session);self.assertGreaterEqual(t.closed,1)
     self.assertEqual(t.calls.count('tools/call'),0 if case=='duplicate_grant' else 1)
 def test_earthdata_structured_text(self):
  route="earthdata.collections";pin=PINS[route]
  class Client:
   def __init__(self,text):self.text=text
   def initialize(self):pass
   def list_tools(self):return [{"name":pin["name"],"inputSchema":pin["schema"],"annotations":{} if pin.get("reviewedMissingHint") else {"readOnlyHint":True}}]
   def call_tool(self,*args):return {"content":[{"type":"text","text":self.text}]}
  for text in ('{"status":"error","status":"success"}','{"status":"success","ignored":1e400}','{"status":"success","x":"\\ud800"}'):
   with self.assertRaises(ProviderError):execute(route,{"keyword":"ocean","limit":1},lambda _:Client(text))
  r=execute(route,{"keyword":"ocean","limit":1},lambda _:Client('{"status":"success","results":[]}'));self.assertEqual(r["content"][0]["text"],'{"status":"success","results":[]}')
if __name__=='__main__':unittest.main()
