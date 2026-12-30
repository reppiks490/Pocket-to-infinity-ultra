import json, os, tempfile, unittest
from unittest.mock import patch
from pathlib import Path
from receipt_journal import Journal, GENESIS
from pocket_executor import Refused

def r(n): return {'request_id':f'r{n}','route':'math.summary','status':'EXECUTED'}
class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.path=Path(self.tmp.name)/'journal.json'; self.j=Journal(self.path)
    def tearDown(self): self.tmp.cleanup()
    def test_cap_refuses_without_replacing_valid_snapshot(self):
        h=self.j.append(r(1)); prior=self.path.read_bytes()
        with patch('receipt_journal.MAX_JOURNAL_BYTES',len(prior),create=True):
            with self.assertRaises(Refused): self.j.append(r(2),h)
            self.assertEqual(self.path.read_bytes(),prior);self.assertEqual(self.j.read(h)[1],h)
            self.assertFalse(self.j.lock.exists());self.assertEqual(list(self.path.parent.glob('.pocket-journal-*')),[])
    def test_old_exact_replay_returns_current_head(self):
        h1=self.j.append(r(1)); h2=self.j.append(r(2),h1); prior=self.path.read_bytes()
        self.assertEqual(self.j.append(r(1),h2),h2); self.assertEqual(self.path.read_bytes(),prior)
        with self.assertRaises(Refused): self.j.append(r(1),h1)
    @unittest.skipUnless(os.name=='posix','directory fsync is POSIX')
    def test_post_replace_sync_fault_can_reconcile_without_duplicate(self):
        h1=self.j.append(r(1)); real=os.fsync; calls=[]
        def fail_dir(fd):
            calls.append(fd)
            if len(calls)==3: raise OSError('fixture directory sync fault')
            return real(fd)
        with patch('receipt_journal.os.fsync',side_effect=fail_dir):
            with self.assertRaisesRegex(Refused,'commit uncertain'): self.j.append(r(2),h1)
        rows,h2=self.j.read();self.assertNotEqual(h1,h2);self.assertEqual(len(rows),2)
        self.assertFalse(self.j.lock.exists())
        with self.assertRaises(Refused): self.j.append(r(2),h1)
        self.assertEqual(self.j.append(r(2),h2),h2);self.assertEqual(len(self.j.read(h2)[0]),2)
    def test_invalid_journal_json_is_refused(self):
        self.path.write_text('{broken')
        with self.assertRaises(Refused): self.j.read()
    def test_invalid_utf8_is_refused(self):
        self.path.write_bytes(b'\xff')
        with self.assertRaises(Refused): self.j.read()
    def test_exact_cap_boundary_and_pinned_replay(self):
        h=self.j.append(r(1)); content=self.path.read_bytes()
        with patch('receipt_journal.MAX_JOURNAL_BYTES',len(content)):
            self.assertEqual(self.j.read(h)[1],h)
            self.assertEqual(self.j.append(r(1),h),h)
            self.assertEqual(self.path.read_bytes(),content)
        with patch('receipt_journal.MAX_JOURNAL_BYTES',len(content)-1):
            with self.assertRaises(Refused):self.j.read(h)
    def test_pre_replace_write_failure_keeps_bytes_and_head(self):
        h=self.j.append(r(1)); content=self.path.read_bytes()
        with patch('receipt_journal.os.replace',side_effect=OSError('simulated rename failure')):
            with self.assertRaises(OSError):self.j.append(r(2),h)
        self.assertEqual(self.path.read_bytes(),content);self.assertEqual(self.j.read(h)[1],h)
        self.assertEqual(list(self.path.parent.glob('.pocket-journal-*')),[])
        self.assertFalse(self.j.lock.exists());self.assertNotEqual(self.j.append(r(2),h),h)
    def test_malformed_receipt_identity_and_nan_refused(self):
        h=self.j.append(r(1)); original=json.loads(self.path.read_bytes())
        for key,value in [('request_id',[]),('duration_ms',float('nan'))]:
            malformed=json.loads(json.dumps(original));malformed[0]['receipt'][key]=value
            self.path.write_text(json.dumps(malformed))
            with self.assertRaises(Refused):self.j.read(h)
        self.path.write_text(json.dumps(original));self.assertEqual(self.j.read(h)[1],h)
if __name__=='__main__':unittest.main()
