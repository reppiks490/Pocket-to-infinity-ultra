"""Deadline exhausted by selector preparation must avoid launching child."""
import os,sys,tempfile,types,unittest
from unittest.mock import patch
import pocket
@unittest.skipUnless(os.name=='posix','POSIX fixture')
class LaunchDeadline(unittest.TestCase):
    def test_selector_preparation_runs_past_deadline_no_launch(self):
        for tick in (1,1.01):
            with self.subTest(tick=tick),tempfile.TemporaryDirectory() as root:
                now=[0];sel=pocket.selectors.DefaultSelector()
                def setup():now[0]=tick;return sel
                with patch.object(pocket,'time',types.SimpleNamespace(monotonic=lambda:now[0])),patch.object(pocket.selectors,'DefaultSelector',side_effect=setup),patch.object(pocket.subprocess,'Popen',side_effect=AssertionError('must not launch')) as spawn,patch.object(sel,'close',wraps=sel.close) as close:
                    with self.assertRaises(pocket.Refusal) as e:
                        pocket.bounded_bridge([sys.executable,'-I','-B','-c','print("fixture")'],root,{'HOME':root},b'',timeout=1,limit=1024)
                    self.assertEqual(e.exception.code,'DEADLINE_EXCEEDED')
                    spawn.assert_not_called();close.assert_called_once()
    def test_selector_preparation_before_deadline_allows_inert_echo(self):
        with tempfile.TemporaryDirectory() as root:
            now=[0];sel=pocket.selectors.DefaultSelector()
            def setup():now[0]=.25;return sel
            with patch.object(pocket,'time',types.SimpleNamespace(monotonic=lambda:now[0])),patch.object(pocket.selectors,'DefaultSelector',side_effect=setup):
                r=pocket.bounded_bridge([sys.executable,'-I','-B','-c','import sys;sys.stdout.buffer.write(sys.stdin.buffer.read())'],root,{'HOME':root},b'fixture',timeout=1,limit=1024)
                self.assertEqual(r.stdout,b'fixture')
