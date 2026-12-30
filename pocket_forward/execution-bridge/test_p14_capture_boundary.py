import json,os,tempfile,subprocess,sys,unittest
from pathlib import Path
from unittest.mock import patch
from evidence_manifest import EvidenceLedger,runtime_identity,read_json,Refused,verify_manifest
class CaptureBoundary(unittest.TestCase):
 def test_real_duplicate_and_oversize_never_dispatch(self):
  root=Path(__file__).resolve().parent
  with tempfile.TemporaryDirectory() as d:
   ledger=Path(d)/'evidence.json'
   req={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"pocket_execute","arguments":{"route":"math.summary","arguments":{"values":[1,3]},"mode":"execute"}}}
   valid=json.dumps(req,separators=(',',':')).encode()
   dup=valid.replace(b'"mode":"execute"',b'"mode":"plan","mode":"execute"')
   large=valid.replace(b'"values":[1,3]',b'"values":[1,3],"x":"'+b'a'*300000+b'"')
   p=subprocess.run([sys.executable,'evidence_stdio.py','--evidence-log',str(ledger)],cwd=root,input=dup+b'\n'+large+b'\n'+valid+b'\n',capture_output=True,check=True,timeout=15)
   rows=[json.loads(x) for x in p.stdout.splitlines()]
   self.assertEqual(len(rows),3);self.assertEqual([x.get('error',{}).get('code') for x in rows[:2]],[-32700,-32700])
   actual=json.loads(rows[2]['result']['content'][0]['text']);self.assertEqual(actual['status'],'EXECUTED');self.assertEqual(actual['result']['mean'],2);self.assertEqual(actual['evidence_status'],'RECORDED')
   m=read_json(ledger);self.assertEqual(verify_manifest(m,actual['evidence_head_sha256'])['count'],1)
 def test_evidence_file_growth_after_stat_refused(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'test.json';p.write_text('{}')
   # Deterministically grow actual bytes after initial size check, just before open.
   original_stat=Path.stat;original_open=os.open;grown=False
   def grow():
    nonlocal grown
    if not grown:grown=True;p.write_bytes(b'{"x":"'+b'a'*200+b'"}')
   def checked_stat(path,*a,**kw):
    result=original_stat(path,*a,**kw)
    if path==p and kw.get("follow_symlinks",True):grow()
    return result
   def opened(path,*a,**kw):
    if Path(path)==p:grow()
    return original_open(path,*a,**kw)
   with patch('evidence_manifest.MAX_BYTES',128),patch.object(Path,'stat',checked_stat),patch('evidence_manifest.os.open',side_effect=opened):
    with self.assertRaises(Refused):read_json(p)
   self.assertTrue(grown)
 def test_regular_and_symlink_refused(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'a';p.write_text('{"ok":1}');self.assertEqual(read_json(p),{'ok':1})
   q=Path(d)/'link'
   try:q.symlink_to(p)
   except OSError:self.skipTest('symlink unavailable')
   with self.assertRaises(Refused):read_json(q)
 def test_deep_json_refused(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'deep';p.write_text('['*1200+'0'+']'*1200)
   with self.assertRaises(Refused):read_json(p)
if __name__=='__main__':unittest.main()
