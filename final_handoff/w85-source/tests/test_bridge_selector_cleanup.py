"""A selector close fault must never escape as an untyped diagnostic."""
import subprocess,sys,tempfile,types,unittest
from unittest.mock import patch
import pocket
class SelectorCleanup(unittest.TestCase):
    def close_fault(self,sel):
        original=sel.close
        def fail():
            original()
            raise OSError("synthetic hidden diagnostic")
        return fail
    def test_post_reap_selector_close_failure_refuses_but_child_reaped(self):
        sel=pocket.selectors.DefaultSelector()
        children=[];spawn=pocket.subprocess.Popen
        def capture(*args,**kwargs):
            p=spawn(*args,**kwargs);children.append(p);return p
        with tempfile.TemporaryDirectory() as tmp,patch.object(pocket.selectors,"DefaultSelector",return_value=sel),patch.object(sel,"close",side_effect=self.close_fault(sel)),patch.object(pocket.subprocess,"Popen",side_effect=capture):
            with self.assertRaises(pocket.Refusal) as e:
                pocket.bounded_bridge([sys.executable,"-I","-B","-c","import sys;sys.stdin.buffer.read();print('fixture')"],tmp,{"PATH":"/usr/bin:/bin"},b"x",timeout=2)
        self.assertEqual(e.exception.code,"BRIDGE_CLEANUP_UNVERIFIED");self.assertEqual(len(children),1);self.assertIsNotNone(children[0].poll())
    def test_pre_spawn_launch_failure_and_close_failure_are_typed(self):
        sel=pocket.selectors.DefaultSelector()
        with tempfile.TemporaryDirectory() as tmp,patch.object(pocket.selectors,"DefaultSelector",return_value=sel),patch.object(sel,"close",side_effect=self.close_fault(sel)),patch.object(pocket.subprocess,"Popen",side_effect=OSError("fixture")):
            with self.assertRaises(pocket.Refusal) as e:
                pocket.bounded_bridge(["inert"],tmp,{},b"x",timeout=2)
        self.assertEqual(e.exception.code,"BRIDGE_CLEANUP_UNVERIFIED")
    def test_pre_spawn_deadline_and_close_failure_never_launch(self):
        sel=pocket.selectors.DefaultSelector();now=[0]
        def make():now[0]=3;return sel
        with tempfile.TemporaryDirectory() as tmp,patch.object(pocket,"time",types.SimpleNamespace(monotonic=lambda:now[0])),patch.object(pocket.selectors,"DefaultSelector",side_effect=make),patch.object(sel,"close",side_effect=self.close_fault(sel)),patch.object(pocket.subprocess,"Popen") as spawn:
            with self.assertRaises(pocket.Refusal) as e:pocket.bounded_bridge(["inert"],tmp,{},b"x",timeout=2)
            spawn.assert_not_called()
        self.assertEqual(e.exception.code,"BRIDGE_CLEANUP_UNVERIFIED")
