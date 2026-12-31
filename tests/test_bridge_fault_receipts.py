"""Synthetic post-spawn pipe faults; no native bridge or external services."""
import os,pathlib,sys,tempfile,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

@unittest.skipUnless(os.name=="posix","POSIX process pipe fixture")
class BridgeFaultReceipt(unittest.TestCase):
    def test_post_spawn_selector_errors_are_typed_and_child_stops(self):
        for method in ("register","select"):
            with self.subTest(method=method),tempfile.TemporaryDirectory() as root:
                sel=pocket.selectors.DefaultSelector()
                children=[]
                spawn=pocket.subprocess.Popen
                def capture(*args,**kwargs):
                    child=spawn(*args,**kwargs)
                    children.append(child)
                    return child
                with patch.object(pocket.selectors,"DefaultSelector",return_value=sel),patch.object(sel,method,side_effect=OSError("synthetic hidden diagnostic")),patch.object(pocket.subprocess,"Popen",side_effect=capture):
                    try:
                        with self.assertRaises(pocket.Refusal) as exc:
                            pocket.bounded_bridge([sys.executable,"-I","-B","-c","import time;time.sleep(30)"],root,{"PATH":"/usr/bin:/bin","HOME":root},b"fixture",timeout=1,limit=1024)
                        self.assertEqual(exc.exception.code,"BRIDGE_IO_FAILED")
                        self.assertNotIn("synthetic hidden diagnostic",str(exc.exception))
                        self.assertEqual(len(children),1)
                        self.assertIsNotNone(children[0].poll())
                    finally:
                        for child in children:
                            if child.poll() is None:child.kill();child.wait()
