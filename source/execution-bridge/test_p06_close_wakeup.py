import unittest,threading,time,sys,tempfile
from mcp_stdio_client import StdioTransport
from pocket_executor import ProviderError
class CloseWakeTests(unittest.TestCase):
 def test_external_close_interrupts_inflight_response_without_waiting_deadline(self):
  with tempfile.TemporaryDirectory() as td:
   t=StdioTransport([sys.executable,'-u','-c','import sys,time;sys.stdin.readline();time.sleep(60)'],td,timeout_s=8)
   outcome=[]
   def send():
    try:t.post({'jsonrpc':'2.0','id':'own-fixture','method':'tools/list'}, {})
    except Exception as e:outcome.append(e)
   worker=threading.Thread(target=send,daemon=True);worker.start()
   until=time.monotonic()+1
   while (t.writer is None or t.writer.ident is None) and time.monotonic()<until:time.sleep(.01)
   self.assertIsNotNone(t.writer);t.writer.join(1)
   try:
    t.close();worker.join(.8)
    self.assertFalse(worker.is_alive(),'externally closed transport left request blocked until original deadline')
    self.assertEqual(len(outcome),1);self.assertIsInstance(outcome[0],ProviderError)
    self.assertTrue(t.poisoned);self.assertIsNotNone(t.process.poll())
    with self.assertRaises(ProviderError):t.post({'jsonrpc':'2.0','id':'second','method':'tools/list'},{})
   finally:t.close();worker.join(9)
 def test_parallel_close_releases_blocked_write_and_is_idempotent(self):
  with tempfile.TemporaryDirectory() as td:
   t=StdioTransport([sys.executable,'-u','-c','import time;time.sleep(60)'],td,timeout_s=8)
   outcome=[];errors=[]
   def send():
    try:t.post({'jsonrpc':'2.0','id':'own-fixture','method':'tools/call','params':{'text':'x'*60000}}, {})
    except Exception as e:outcome.append(e)
   def end():
    try:t.close()
    except Exception as e:errors.append(e)
   sender=threading.Thread(target=send,daemon=True);sender.start()
   until=time.monotonic()+1
   while (t.writer is None or t.writer.ident is None) and time.monotonic()<until:time.sleep(.01)
   self.assertIsNotNone(t.writer)
   a=threading.Thread(target=end);b=threading.Thread(target=end);a.start();b.start()
   sender.join(.8)
   self.assertFalse(sender.is_alive(),'closed write should wake before old deadline')
   a.join(6);b.join(6);self.assertFalse(a.is_alive() or b.is_alive());self.assertEqual(errors,[])
   self.assertEqual(len(outcome),1);self.assertIsInstance(outcome[0],ProviderError)
   self.assertIsNotNone(t.process.poll());self.assertFalse(t.reader.is_alive())
   t.close()
if __name__=='__main__':unittest.main()
