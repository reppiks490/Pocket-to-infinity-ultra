"""Ordinary interoperability with compliant MCP provider response media/framing."""
import json,unittest
from mcp_http import MCPClient
from pocket_executor import ProviderError
CONTENT='Line separator \u2028 and paragraph separator \u2029 preserved'
CASES=[('application/json','json','\n'),('Application/JSON; Charset=UTF-8','json','\n'),('text/event-stream','sse','\n'),('Text/Event-Stream; charset=utf-8','sse','\r\n'),('text/event-stream','sse','\r')]
class Transport:
 def __init__(self,media,kind,sep):self.media=media;self.kind=kind;self.sep=sep;self.calls=[]
 def post(self,req,headers):
  self.calls.append(req['method']);m=req['method']
  if m=='notifications/initialized':return 202,{},''
  if m=='initialize':result={'protocolVersion':'2025-11-25','capabilities':{'tools':{}}}
  elif m=='tools/list':result={'tools':[{'name':'sample'}]}
  else:result={'content':[{'type':'text','text':CONTENT}]}
  raw=json.dumps({'jsonrpc':'2.0','id':req['id'],'result':result},ensure_ascii=False)
  if self.kind=='sse':raw=self.sep.join(['event: message','data: '+raw,'',''])
  return 200,{'Content-Type':self.media,'Mcp-Session-Id':'fixture'},raw
class MediaFraming(unittest.TestCase):
 def test_compliant_media_and_line_endings(self):
  for media,kind,sep in CASES:
   with self.subTest(media=media,sep=repr(sep)):
    t=Transport(media,kind,sep);c=MCPClient(t);c.initialize();self.assertEqual(c.list_tools(),[{'name':'sample'}]);self.assertEqual(c.call_tool('sample',{})['content'][0]['text'],CONTENT);self.assertEqual(t.calls,['initialize','notifications/initialized','tools/list','tools/call'])
 def test_unsupported_media_remains_unavailable(self):
  t=Transport('text/plain','json','\n');c=MCPClient(t)
  with self.assertRaises(ProviderError):c.initialize()
  self.assertIsNone(c.version);self.assertIsNone(c.session);self.assertEqual(t.calls,['initialize'])
