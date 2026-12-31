"""Synthetic monotonic deadline observation; no product app or external I/O."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import types
import unittest
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pocket

@unittest.skipUnless(os.name == "posix", "POSIX synthetic process")
class DeadlineObservation(unittest.TestCase):
    def run_boundary(self, boundary, tick):
        clock=[0.0]
        real_spawn=pocket.subprocess.Popen
        children=[]
        sel=pocket.selectors.DefaultSelector()
        original_unregister=sel.unregister
        def capture(*a, **kw):
            p=real_spawn(*a,**kw); children.append(p)
            orig=p.wait
            def wait(timeout=None):
                code=orig(timeout=timeout)
                if timeout is not None and boundary=="wait": clock[0]=tick
                return code
            p.wait=wait
            return p
        def unregister(stream):
            result=original_unregister(stream)
            if not sel.get_map() and boundary=="pipes":
                # The synthetic program has completed. Model delayed observer
                # scheduling between final EOF and the final wait.
                children[0].wait(timeout=2)
                clock[0]=tick
            return result
        with tempfile.TemporaryDirectory() as root:
            try:
                with patch.object(pocket,"time",types.SimpleNamespace(monotonic=lambda: clock[0])), patch.object(pocket.selectors,"DefaultSelector",return_value=sel), patch.object(sel,"unregister",side_effect=unregister), patch.object(pocket.subprocess,"Popen",side_effect=capture):
                    return pocket.bounded_bridge([sys.executable,"-I","-B","-c","print('fixture')"],root,{"PATH":"/usr/bin:/bin","HOME":root},b"",timeout=1,limit=1024)
            finally:
                self.assertEqual(len(children),1)
                self.assertIsNotNone(children[0].poll())
    def test_late_observed_final_wait_refuses(self):
        for tick in (1.0,1.001):
            with self.subTest(tick=tick):
                with self.assertRaises(pocket.Refusal) as exc:self.run_boundary("wait",tick)
                self.assertEqual(exc.exception.code,"DEADLINE_EXCEEDED")
    def test_late_last_pipe_observation_refuses(self):
        with self.assertRaises(pocket.Refusal) as exc:self.run_boundary("pipes",1.01)
        self.assertEqual(exc.exception.code,"DEADLINE_EXCEEDED")
    def test_before_deadline_positive(self):
        for boundary in ("wait","pipes"):
            with self.subTest(boundary=boundary):
                r=self.run_boundary(boundary,0.99)
                self.assertEqual(r.returncode,0)
                self.assertEqual(r.stdout,b"fixture\n")
                self.assertEqual(r.stderr,b"")
