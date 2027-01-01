"""Cleanup is an explicit bounded observation, not an unbounded context wait."""
import subprocess,sys,tempfile,unittest
from unittest.mock import Mock,patch
import pocket
class CleanupDeadline(unittest.TestCase):
    def proc(self):
        return Mock(pid=987654,stdin=Mock(),stdout=Mock(),stderr=Mock())
    def test_unreaped_process_reports_cleanup_unverified(self):
        p=self.proc();p.wait.side_effect=subprocess.TimeoutExpired('fixture',1)
        with patch.object(pocket.os,'killpg') as kill:
            with self.assertRaises(pocket.Refusal) as e:pocket.cleanup_bridge_process(p)
        self.assertEqual(e.exception.code,'BRIDGE_CLEANUP_UNVERIFIED');p.wait.assert_called_once_with(timeout=1);kill.assert_called_once();p.stdin.close.assert_called_once();p.stdout.close.assert_called_once();p.stderr.close.assert_called_once()
    def test_group_signal_failure_distinct_even_if_direct_child_reaped(self):
        p=self.proc()
        with patch.object(pocket.os,'killpg',side_effect=PermissionError('fixture')):
            with self.assertRaises(pocket.Refusal) as e:pocket.cleanup_bridge_process(p)
        self.assertEqual(e.exception.code,'BRIDGE_CLEANUP_UNVERIFIED');p.kill.assert_called_once();p.wait.assert_called_once_with(timeout=1)
    def test_absent_group_and_successful_reap_preserve_result(self):
        p=self.proc()
        with patch.object(pocket.os,'killpg',side_effect=ProcessLookupError()):pocket.cleanup_bridge_process(p)
        p.kill.assert_not_called();p.wait.assert_called_once_with(timeout=1)
    def test_real_inert_child_has_no_implicit_unbounded_wait(self):
        calls=[];spawn=pocket.subprocess.Popen
        def capture(*args,**kwargs):
            child=spawn(*args,**kwargs);wait=child.wait
            def bounded(timeout=None):
                calls.append(timeout);return wait(timeout=timeout)
            child.wait=bounded;return child
        with tempfile.TemporaryDirectory()as tmp,patch.object(pocket.subprocess,'Popen',side_effect=capture):
            r=pocket.bounded_bridge([sys.executable,'-I','-B','-c','import sys;sys.stdin.buffer.read();print("fixture")'],tmp,{'PATH':'/usr/bin:/bin','HOME':tmp},b'input',timeout=2)
        self.assertEqual(r.stdout,b'fixture\n');self.assertEqual(r.returncode,0)
        self.assertGreaterEqual(len(calls),2);self.assertTrue(all(type(x) in (float,int) and x>0 for x in calls));self.assertEqual(calls[-1],1)
