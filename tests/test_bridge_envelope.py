"""Inert POSIX child process boundary controls, no native bridge."""
import hashlib,os,pathlib,subprocess,sys,tempfile,time,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

@unittest.skipUnless(os.name=="posix","POSIX process group fixture")
class BridgeEnvelope(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=pathlib.Path(tmp.name)
        self.env={"PATH":"/usr/bin:/bin","HOME":tmp.name}
    def run_child(self,script,data=b"",timeout=2,limit=1024):
        return pocket.bounded_bridge([sys.executable,"-I","-B","-c",script],str(self.root),self.env,data,timeout=timeout,limit=limit)
    def test_closed_all_pipes_does_not_escape_deadline(self):
        # The child reads the fixture, closes every stdio pipe, then sleeps.
        # Parent must still apply deadline to wait, not report empty success.
        script="import os,sys,time,pathlib;sys.stdin.buffer.read();os.close(0);os.close(1);os.close(2);time.sleep(.4);pathlib.Path('late').write_text('late')"
        with self.assertRaises(pocket.Refusal) as exc:self.run_child(script,b"fixture",timeout=.08)
        self.assertEqual(exc.exception.code,"DEADLINE_EXCEEDED")
        time.sleep(.45)
        self.assertFalse((self.root/"late").exists())
    def test_simulated_keyboard_interrupt_cleans_actual_inert_child(self):
        children=[];spawn=pocket.subprocess.Popen
        def capture(*a,**k):
            child=spawn(*a,**k);children.append(child);return child
        sel=pocket.selectors.DefaultSelector()
        with patch.object(pocket.selectors,"DefaultSelector",return_value=sel),patch.object(sel,"select",side_effect=KeyboardInterrupt),patch.object(pocket.subprocess,"Popen",side_effect=capture):
            try:
                with self.assertRaises(KeyboardInterrupt):self.run_child("import time;time.sleep(5)")
                self.assertEqual(len(children),1)
                self.assertIsNotNone(children[0].poll())
            finally:
                for child in children:
                    if child.poll() is None:child.kill();child.wait()
    def test_exact_mebibyte_boundary_and_one_over(self):
        data=b"A"*(1024*1024)
        ok=self.run_child("import sys;sys.stdout.buffer.write(sys.stdin.buffer.read())",data,limit=len(data),timeout=5)
        self.assertEqual(hashlib.sha256(ok.stdout).digest(),hashlib.sha256(data).digest())
        with self.assertRaises(pocket.Refusal) as exc:self.run_child("import sys;sys.stdout.buffer.write(sys.stdin.buffer.read()+b'X')",data,limit=len(data),timeout=5)
        self.assertEqual(exc.exception.code,"OUTPUT_LIMIT")
    def test_fake_app_environment_not_inherited_and_temp_home_removed(self):
        app=self.root/"app";app.mkdir();(app/"MCPLaunch.py").write_text("# inert")
        captured={}
        def fake(argv,cwd,env,data,*args,**kwargs):
            captured.update(env)
            self.assertTrue(pathlib.Path(env["HOME"]).is_dir())
            return subprocess.CompletedProcess([],0,b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"ok":true}}}',b'')
        with patch.dict(os.environ,{"HTTP_PROXY":"synthetic-marker","FIXTURE_SECRET":"synthetic-marker","HOME":"synthetic-marker"}),patch.object(pocket,"ROOT",self.root),patch.object(pocket,"APP",app),patch.object(pocket,"bounded_bridge",side_effect=fake):
            self.assertEqual(pocket.mcp_call("fixture",{}),{"ok":True})
        self.assertEqual(set(captured),{"PATH","HOME","TMPDIR","LANG"})
        self.assertNotIn("synthetic-marker",captured.values())
        self.assertEqual(captured["HOME"],captured["TMPDIR"])
        self.assertFalse(pathlib.Path(captured["HOME"]).exists())
