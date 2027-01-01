"""No pipe I/O after an observed elapsed deadline."""
import os,sys,tempfile,types,unittest
from unittest.mock import patch
import pocket

@unittest.skipUnless(os.name=='posix','POSIX inert process')
class EventDeadline(unittest.TestCase):
    def boundary(self,tick):
        clock=[0.0]; operations=[];children=[]
        selector=pocket.selectors.DefaultSelector()
        real_select=selector.select
        real_spawn=pocket.subprocess.Popen
        def select(timeout):
            result=real_select(timeout)
            if result:clock[0]=tick
            return result
        def spawn(*a,**kw):
            p=real_spawn(*a,**kw);children.append(p);return p
        class Proxy:
            def __getattr__(self,k):return getattr(os,k)
            def write(self,*a):
                operations.append(('write',clock[0]));return os.write(*a)
            def read(self,*a):
                operations.append(('read',clock[0]));return os.read(*a)
        with tempfile.TemporaryDirectory() as root:
            with patch.object(pocket,'time',types.SimpleNamespace(monotonic=lambda:clock[0])),patch.object(pocket,'os',Proxy()),patch.object(pocket.selectors,'DefaultSelector',return_value=selector),patch.object(selector,'select',side_effect=select),patch.object(pocket.subprocess,'Popen',side_effect=spawn):
                try:
                    if tick>=1:
                        with self.assertRaises(pocket.Refusal) as exc:
                            pocket.bounded_bridge([sys.executable,'-I','-B','-c','import sys;sys.stdout.buffer.write(sys.stdin.buffer.read())'],root,{'HOME':root,'PATH':'/usr/bin:/bin'},b'fixture',timeout=1,limit=1024)
                        self.assertEqual(exc.exception.code,'DEADLINE_EXCEEDED')
                    else:
                        r=pocket.bounded_bridge([sys.executable,'-I','-B','-c','import sys;sys.stdout.buffer.write(sys.stdin.buffer.read())'],root,{'HOME':root,'PATH':'/usr/bin:/bin'},b'fixture',timeout=1,limit=1024)
                        self.assertEqual(r.stdout,b'fixture')
                finally:
                    self.assertEqual(len(children),1);self.assertIsNotNone(children[0].poll())
        return operations
    def test_exact_deadline_after_select_no_io(self):self.assertEqual(self.boundary(1.0),[])
    def test_late_ready_after_select_no_io(self):self.assertEqual(self.boundary(1.01),[])
    def test_before_deadline_still_delivers(self):self.assertTrue(self.boundary(.9))
