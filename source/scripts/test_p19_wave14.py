"""Read-only intake verification against exact build identity."""
import hashlib,importlib.util,json,pathlib,tempfile,unittest,zipfile,subprocess,sys
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('transfer14',ROOT/'portable/Transfer.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
def dg(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Intake(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name);self.a=self.root/'a.zip';self.b=self.root/'b.zip';self.pa=self.root/'a';self.pb=self.root/'b'
  for path,byte in ((self.a,b'a'),(self.b,b'b')):
   with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_STORED) as z:z.writestr('same-name.bin',byte*(2*v.MIB+10))
  self.ha=dg(self.a);self.hb=dg(self.b);self.r=v.split_zip(self.a,self.pa,1,self.ha);v.split_zip(self.b,self.pb,1,self.hb)
 def check(self):return v.check_parts(self.pa,self.ha,self.r['manifest_sha256'])
 def test_complete_no_write(self):
  before={x.name:dg(x) for x in self.pa.iterdir()};r=self.check();self.assertEqual(r['verified_archive_sha256'],self.ha);self.assertEqual(r['status'],'COMPLETE');self.assertEqual(before,{x.name:dg(x) for x in self.pa.iterdir()});self.assertEqual(r['verified_bytes'],self.a.stat().st_size)
 def test_build_mixing(self):
  name=v.filename(2);(self.pa/name).write_bytes((self.pb/name).read_bytes());r=self.check();self.assertEqual(r['status'],'INCOMPLETE');self.assertEqual(r['invalid_parts'],[name]);self.assertIsNone(r['verified_archive_sha256'])
 def test_missing_and_resume(self):
  name=v.filename(1);p=self.pa/name;data=p.read_bytes();p.unlink();r=self.check();self.assertEqual(r['missing_parts'],[name]);self.assertEqual(r['verified_bytes'],self.a.stat().st_size-len(data));p.write_bytes(data);self.assertEqual(self.check()['status'],'COMPLETE')
 def test_wrong_manifest(self):
  (self.pa/v.MANIFEST).write_bytes((self.pb/v.MANIFEST).read_bytes())
  with self.assertRaises(v.Refused):self.check()
  with self.assertRaises(v.Refused):v.check_parts(self.pa,self.ha)
 def test_wrong_digest_even_rewritten_part_sha(self):
  name=v.filename(1);p=self.pa/name;p.write_bytes((self.pb/name).read_bytes());m=json.loads((self.pa/v.MANIFEST).read_bytes());m['parts'][0]['sha256']=dg(p);(self.pa/v.MANIFEST).write_bytes(v.encode(m));r=v.check_parts(self.pa,self.ha);self.assertTrue(r['whole_hash_mismatch']);self.assertFalse(r['invalid_parts']);self.assertIsNone(r['verified_archive_sha256'])
 def test_extra_and_invalid(self):
  (self.pa/'extra.bin').write_bytes(b'x');(self.pa/v.filename(2)).write_bytes(b'truncated');r=self.check();self.assertEqual(r['unexpected_files'],['extra.bin']);self.assertEqual(r['invalid_parts'],[v.filename(2)])
 def test_cli_exit(self):
  command=[sys.executable,'-I','-B',str(ROOT/'portable/Transfer.py'),'check',str(self.pa),'--expected-sha256',self.ha,'--expected-manifest-sha256',self.r['manifest_sha256']]
  r=subprocess.run(command,capture_output=True,text=True);self.assertEqual(r.returncode,0);self.assertEqual(json.loads(r.stdout)['status'],'COMPLETE')
  (self.pa/v.filename(1)).unlink();r=subprocess.run(command,capture_output=True,text=True);self.assertEqual(r.returncode,1);self.assertEqual(json.loads(r.stdout)['status'],'INCOMPLETE')
if __name__=='__main__':unittest.main()
