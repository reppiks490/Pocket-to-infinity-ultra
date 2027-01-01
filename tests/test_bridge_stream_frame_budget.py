"""Reject excess physical frames before waiting for a terminal child."""
import os,unittest
from unittest.mock import patch
import pocket
import test_bridge_bounds as f
@unittest.skipUnless(os.name=='posix','POSIX process fixture')
class StreamingFrames(unittest.TestCase):
    setUp=f.BridgeBound.setUp
    run_fixture=f.BridgeBound.run_fixture
    def test_excess_frames_precede_deadline(self):
        with patch.object(pocket,'MAX_BRIDGE_FRAMES',2):
            with self.assertRaises(pocket.Refusal) as err:self.run_fixture("import sys,time;sys.stdout.write('a\\nb\\nc');sys.stdout.flush();time.sleep(2)",timeout=.5)
            self.assertEqual(err.exception.code,'OUTPUT_LIMIT')
    def test_exact_final_partial_and_terminated_frames(self):
        with patch.object(pocket,'MAX_BRIDGE_FRAMES',2):
            for raw in ('a\nb','a\nb\n'):
                self.assertEqual(self.run_fixture(f'print({raw!r},end="")').stdout,raw.encode())
    def test_stderr_not_counted_as_stdout_frames(self):
        with patch.object(pocket,'MAX_BRIDGE_FRAMES',1):
            r=self.run_fixture("import sys;sys.stderr.write('x\\n'*10);print('ok')")
            self.assertEqual(r.stdout,b'ok\n');self.assertEqual(r.stderr,b'')
