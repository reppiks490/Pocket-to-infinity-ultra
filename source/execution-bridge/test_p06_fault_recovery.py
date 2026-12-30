import json, sys, tempfile, time, threading, unittest
from pathlib import Path
from mcp_http import MCPClient
from mcp_stdio_client import StdioTransport
from pocket_executor import ProviderError, Refused

class FaultTransport:
    def __init__(self): self.calls=[]; self.fault=None; self.closed=False
    def close(self): self.closed=True
    def post(self, req, headers):
        self.calls.append((req,headers)); method=req['method']
        if method=='notifications/initialized': return (500 if self.fault=='notify' else 202),{},''
        result={'protocolVersion':'2025-11-25','capabilities':{'tools':{}}} if method=='initialize' else {'content':[{'type':'text','text':'ok'}]}
        if self.fault=='unsupported': result={'protocolVersion':'unknown','capabilities':{'tools':{}}}
        if self.fault=='scalar': result=[]
        if self.fault=='badjson': return 200,{'Content-Type':'application/json'},'{broken'
        if self.fault=='wrongid': return 200,{'Content-Type':'application/json'},json.dumps({'jsonrpc':'2.0','id':'wrong','result':result})
        if self.fault=='disconnect': raise ProviderError('transport disconnected')
        if self.fault=='badcontent': return 200,{'Content-Type':'text/plain'},'oops'
        if self.fault=='badstatus': return 503,{},''
        if self.fault=='rpcerror': return 200,{'Content-Type':'application/json'},json.dumps({'jsonrpc':'2.0','id':req['id'],'error':{'code':-32602,'message':'refused'}})
        return 200,{'Content-Type':'application/json','Mcp-Session-Id':'session-pin'},json.dumps({'jsonrpc':'2.0','id':req['id'],'result':result})

class SessionFaultTests(unittest.TestCase):
    def test_corrupt_transport_fail_closed(self):
        for fault in ['badjson','wrongid','disconnect','badcontent','badstatus','scalar']:
            with self.subTest(fault=fault):
                t=FaultTransport(); c=MCPClient(t); c.initialize(); t.fault=fault
                with self.assertRaises(ProviderError): c.call_tool('test',{})
                self.assertIsNone(c.version); self.assertIsNone(c.session); self.assertTrue(t.closed)
                n=len(t.calls)
                with self.assertRaises(Refused): c.call_tool('test',{})
                self.assertEqual(len(t.calls),n)
    def test_failed_initialize_is_not_initialized(self):
        for fault in ['notify','unsupported','scalar']:
            with self.subTest(fault=fault):
                t=FaultTransport(); c=MCPClient(t); t.fault=fault
                with self.assertRaises(ProviderError): c.initialize()
                self.assertIsNone(c.version); self.assertIsNone(c.session); self.assertTrue(t.closed)
                n=len(t.calls)
                with self.assertRaises(Refused): c.list_tools()
                self.assertEqual(len(t.calls),n)
    def test_valid_rpc_error_preserves_connection(self):
        t=FaultTransport(); c=MCPClient(t); c.initialize(); t.fault='rpcerror'
        with self.assertRaises(ProviderError): c.call_tool('test',{})
        self.assertFalse(t.closed); self.assertEqual(c.session,'session-pin')
        t.fault=None; self.assertEqual(c.call_tool('test',{})['content'][0]['text'],'ok')

class ProcessFaultTests(unittest.TestCase):
    def test_real_local_pocket_stdio_roundtrip(self):
        cwd=str(Path(__file__).resolve().parent)
        transport=StdioTransport([sys.executable,'-u',str(Path(cwd)/'mcp_stdio.py')],cwd,timeout_s=10)
        try:
            client=MCPClient(transport); client.initialize()
            self.assertIn('pocket_execute',[t['name'] for t in client.list_tools()])
            result=client.call_tool('pocket_execute',{'route':'math.summary','arguments':{'values':[1,3]},'mode':'execute'})
            out=json.loads(result['content'][0]['text'])
            self.assertEqual(out['status'],'EXECUTED')
            self.assertEqual(out['result']['mean'],2)
        finally: transport.close()
        self.assertIsNotNone(transport.process.poll()); self.assertFalse(transport.reader.is_alive())
    @unittest.skipUnless(sys.platform.startswith("linux"),"Linux deterministic small pipe fixture")
    def test_nonreading_provider_write_is_bounded(self):
        with tempfile.TemporaryDirectory() as td:
            t=StdioTransport([sys.executable,'-u','-c',"import time;time.sleep(2.2)"],td,timeout_s=.15)
            import fcntl
            fcntl.fcntl(t.process.stdin.fileno(),fcntl.F_SETPIPE_SZ,4096)
            started=time.monotonic()
            try:
                with self.assertRaisesRegex(ProviderError,'timed out'):
                    t.post({'jsonrpc':'2.0','id':1,'method':'tools/call','params':{'text':'x'*60000}},{})
                self.assertLess(time.monotonic()-started,1.8)
                self.assertTrue(t.poisoned); self.assertIsNotNone(t.process.poll())
            finally: t.close()
    def test_concurrent_second_post_rejected_without_poisoning_first(self):
        with tempfile.TemporaryDirectory() as td:
            # The provider makes the first request stay pending long enough for a competing caller.
            script="import json,sys,time; r=json.loads(sys.stdin.readline()); time.sleep(.3); print(json.dumps({'id':r['id'],'result':{},'jsonrpc':'2.0'}),flush=True)"
            t=StdioTransport([sys.executable,'-u','-c',script],td,timeout_s=1)
            result=[]
            def first():
                try: result.append(t.post({'id':1},{}))
                except Exception as exc: result.append(exc)
            thread=threading.Thread(target=first); thread.start(); time.sleep(.05)
            try:
                with self.assertRaisesRegex(Refused,'single.flight'): t.post({'id':2},{})
                thread.join(2); self.assertEqual(len(result),1); self.assertIsInstance(result[0],tuple)
                self.assertEqual(json.loads(result[0][2])['id'],1); self.assertFalse(t.poisoned)
            finally: t.close(); thread.join(2)
    def test_invalid_utf8_closes_process(self):
        with tempfile.TemporaryDirectory() as td:
            t=StdioTransport([sys.executable,'-u','-c',"import sys,time;sys.stdin.readline();sys.stdout.buffer.write(b'\\xff\\n');sys.stdout.flush();time.sleep(60)"],td,timeout_s=.5)
            try:
                c=MCPClient(t)
                with self.assertRaises(ProviderError): c.initialize()
                self.assertTrue(t.poisoned); self.assertIsNotNone(t.process.poll())
            finally: t.close()
    def test_overproducing_provider_reader_terminates(self):
        with tempfile.TemporaryDirectory() as td:
            t=StdioTransport([sys.executable,'-u','-c',"import sys,time;sys.stdout.write('{}\\n'*100);sys.stdout.flush();time.sleep(60)"],td,timeout_s=.5)
            try:
                deadline=time.monotonic()+1
                while t.q.qsize()<16 and time.monotonic()<deadline: time.sleep(.005)
                self.assertEqual(t.q.qsize(),16)
                t.close(); t.reader.join(.5)
                self.assertFalse(t.reader.is_alive()); self.assertIsNotNone(t.process.poll())
            finally: t.close()

if __name__=='__main__': unittest.main()
