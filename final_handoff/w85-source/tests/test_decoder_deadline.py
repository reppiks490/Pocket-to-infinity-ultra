import os, subprocess, sys, tempfile, unittest, time
from unittest.mock import patch
import restore as r

class DecoderDeadline(unittest.TestCase):
    def attempt(self, program, action):
        true_popen=subprocess.Popen
        children=[]
        def child(command,**kw):
            p=true_popen([sys.executable,'-I','-c',program],**kw)
            children.append(p)
            return p
        with tempfile.TemporaryFile() as archive, patch.object(r.subprocess,'Popen',side_effect=child), patch.object(r,'DECODER_IDLE_SECONDS',0.2,create=True):
            started=time.monotonic()
            try:
                with r.decoded(archive,'fixture.tar.gz') as stream:
                    action(stream)
            finally:
                self.assertTrue(all(p.poll() is not None for p in children))
                self.assertLess(time.monotonic()-started,2)
    def test_stalled_before_output(self):
        with self.assertRaisesRegex(r.Refusal,'decoder.*idle'):
            self.attempt('import time; time.sleep(0.7)',lambda s:s.read(8))
    def test_stalled_after_partial_output(self):
        def read(s):
            self.assertEqual(s.read(8),b'a')
            s.read(8)
        with self.assertRaisesRegex(r.Refusal,'decoder.*idle'):
            self.attempt('import os,time; os.write(1,b"a");time.sleep(0.7)',read)
    def test_hangs_after_eof(self):
        def read(s):
            self.assertEqual(s.read(8),b'')
        with self.assertRaisesRegex(r.Refusal,'decoder.*exit'):
            self.attempt('import os,time; os.close(1);time.sleep(0.7)',read)
    def test_valid_and_bad_exit(self):
        def read(s):
            self.assertEqual(s.read(8),b'abc')
            self.assertEqual(s.read(8),b'')
        self.attempt('import os;os.write(1,b"abc")',read)
        with self.assertRaisesRegex(r.Refusal,'decompression failed'):
            self.attempt('import os,sys;os.write(1,b"abc");sys.exit(3)',read)
