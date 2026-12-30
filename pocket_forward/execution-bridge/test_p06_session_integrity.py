import json,threading,unittest
from pocket_executor import ProviderError,Refused
from mcp_http import MCPClient
class SessionTransport:
 def __init__(self):self.calls=[];self.closed=False;self.initial='pin-1';self.later=None;self.cursor=None;self.pause=False;self.entered=threading.Event();self.release=threading.Event()
 def close(self):self.closed=True
 def post(self,q,h):
  self.calls.append((q,h));m=q['method'];headers={'Content-Type':'application/json'}
  if m=='initialize':
   if self.initial is not None:headers['Mcp-Session-Id']=self.initial
   r={'protocolVersion':'2025-11-25','capabilities':{'tools':{}}}
  else:
   if self.later is not None:headers['Mcp-Session-Id']=self.later
   if m=='notifications/initialized':return 202,headers,''
   if m=='tools/list':r={'tools':[{'name':'a'}]}
   else:
    if self.pause:self.entered.set();self.release.wait(2)
    r={'content':[{'type':'text','text':'ok'}]}
   if m=='tools/list' and self.cursor is not None:r['nextCursor']=self.cursor
  return 200,headers,json.dumps({'jsonrpc':'2.0','id':q['id'],'result':r})
class SessionIntegrityTests(unittest.TestCase):
 def test_mid_session_drift_refused(self):
  t=SessionTransport();c=MCPClient(t);c.initialize();t.later='new-session'
  with self.assertRaises(ProviderError):c.list_tools()
  self.assertTrue(t.closed);self.assertIsNone(c.session);self.assertIsNone(c.version);n=len(t.calls)
  with self.assertRaises(Refused):c.call_tool('x',{})
  self.assertEqual(len(t.calls),n)
 def test_late_session_assignment_refused(self):
  t=SessionTransport();t.initial=None;c=MCPClient(t);c.initialize();t.later='unsolicited'
  with self.assertRaises(ProviderError):c.call_tool('x',{})
  self.assertTrue(t.closed)
 def test_bad_initial_session(self):
  for v in ('','hello world','bad\nheader','x'*1025):
   t=SessionTransport();t.initial=v;c=MCPClient(t)
   with self.subTest(v=v[:10]),self.assertRaises(ProviderError):c.initialize()
   self.assertEqual(len(t.calls),1);self.assertTrue(t.closed)
 def test_same_or_omitted_session_accepted(self):
  t=SessionTransport();c=MCPClient(t);c.initialize()
  for v in (None,'pin-1'):
   t.later=v;self.assertEqual(c.call_tool('x',{})['content'][0]['text'],'ok')
  self.assertEqual(c.session,'pin-1');self.assertFalse(t.closed)
 def test_notification_drift(self):
  t=SessionTransport();t.later='different';c=MCPClient(t)
  with self.assertRaises(ProviderError):c.initialize()
  self.assertTrue(t.closed);self.assertIsNone(c.version)
 def test_nonstring_cursor_and_repeated_cursor_close(self):
  for v in (0,[],{},'repeated','x'*4097):
   t=SessionTransport();c=MCPClient(t);c.initialize();t.cursor=v
   with self.subTest(v=str(v)[:10]),self.assertRaises(ProviderError):c.list_tools()
   self.assertTrue(t.closed);self.assertIsNone(c.version)
 def test_concurrent_client_request_refused_without_dispatch(self):
  t=SessionTransport();c=MCPClient(t);c.initialize();t.pause=True;result=[]
  thread=threading.Thread(target=lambda:result.append(c.call_tool('x',{})));thread.start()
  try:
   self.assertTrue(t.entered.wait(.5));n=len(t.calls)
   with self.assertRaisesRegex(Refused,'busy|single.flight'):c.list_tools()
   self.assertEqual(len(t.calls),n);self.assertFalse(t.closed)
  finally:t.release.set();thread.join(3)
  self.assertEqual(len(result),1);self.assertEqual(result[0]['content'][0]['text'],'ok')
  self.assertFalse(t.closed)
if __name__=='__main__':unittest.main()
