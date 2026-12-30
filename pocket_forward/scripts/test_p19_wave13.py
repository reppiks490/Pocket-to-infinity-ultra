"""Ordinary incomplete/corrupt mobile handoff and no-overwrite behavior."""
import hashlib,importlib.util,json,os,pathlib,tempfile,unittest,zipfile
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('transfer',ROOT/'portable/Transfer.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class T(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=pathlib.Path(self.temp.name);self.src=self.root/'input.zip';self.parts=self.root/'parts';self.dest=self.root/'output.zip'
  with zipfile.ZipFile(self.src,'w',compression=zipfile.ZIP_STORED) as z:z.writestr('fixture.bin',bytes(range(256))*10000)
  self.pin=digest(self.src);self.receipt=v.split_zip(self.src,self.parts,1,self.pin);self.manifest=self.parts/v.MANIFEST;self.m=json.loads(self.manifest.read_text())
 def reject(self,manifest_pin=None):
  with self.assertRaises((v.Refused,OSError)):v.join_zip(self.parts,self.dest,self.pin,manifest_pin)
  self.assertFalse(self.dest.exists());self.assertFalse(list(self.root.glob('.pocket-join-*')))
 def write_manifest(self):self.manifest.write_bytes(v.encode(self.m))
 def test_round_trip(self):
  r=v.join_zip(self.parts,self.dest,self.pin,self.receipt['manifest_sha256']);self.assertEqual(self.src.read_bytes(),self.dest.read_bytes());self.assertEqual(r['archive_sha256'],self.pin);self.assertLessEqual(self.receipt['max_part_bytes'],v.MAX_PART)
 def test_missing(self):
  (self.parts/self.m['parts'][1]['name']).unlink();self.reject()
 def test_extra(self):
  (self.parts/'part-999999.bin').write_bytes(b'x');self.reject()
 def test_duplicate_manifest_index(self):
  self.m['parts'][1]=dict(self.m['parts'][0]);self.write_manifest();self.reject()
 def test_reordered(self):
  self.m['parts'].reverse();self.write_manifest();self.reject()
 def test_truncated(self):
  p=self.parts/self.m['parts'][1]['name'];p.write_bytes(p.read_bytes()[:-1]);self.reject()
 def test_same_size_corruption(self):
  p=self.parts/self.m['parts'][1]['name'];b=p.read_bytes();p.write_bytes(bytes([b[0]^1])+b[1:]);self.reject()
 def test_wrong_manifest_pin(self):self.reject('0'*64)
 def test_wrong_original_pin(self):
  with self.assertRaises(v.Refused):v.join_zip(self.parts,self.dest,'0'*64)
  self.assertFalse(self.dest.exists())
 def test_existing_output(self):
  self.dest.write_bytes(b'keep');before=self.dest.read_bytes()
  with self.assertRaises(v.Refused):v.join_zip(self.parts,self.dest,self.pin)
  self.assertEqual(self.dest.read_bytes(),before)
 def test_existing_split_dir(self):
  before=self.manifest.read_bytes()
  with self.assertRaises(OSError):v.split_zip(self.src,self.parts,1,self.pin)
  self.assertEqual(self.manifest.read_bytes(),before)
 def test_wrong_source_pin(self):
  p=self.root/'different'
  with self.assertRaises(v.Refused):v.split_zip(self.src,p,1,'0'*64)
  self.assertFalse((p/v.MANIFEST).exists())
 def test_bad_manifest_json(self):
  self.manifest.write_text('{"format":"a","format":"b"}');self.reject()
 def test_no_hardlink_support(self):
  with patch.object(v.os,'link',side_effect=OSError('unsupported')):self.reject()
 def test_whole_pin_not_just_per_part(self):
  # Accidental replacement with a fresh per-part SHA is still refused by full pin.
  p=self.parts/self.m['parts'][0]['name'];b=p.read_bytes();p.write_bytes(bytes([b[0]^1])+b[1:]);self.m['parts'][0]['sha256']=digest(p);self.write_manifest();self.reject()
if __name__=='__main__':unittest.main()
