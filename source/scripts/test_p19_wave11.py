"""Pinned ZIP verification must parse exactly the snapshot whose digest was checked.
Benign metadata-only fixtures; never executes swapped archive contents.
"""
import hashlib,importlib.util,io,json,os,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('p19k_verify',ROOT/'portable/Verify.py')
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
def make(path,version):
 files={k:b'placeholder' for k in v.REQUIRED_FILES}
 files['plugin.json']=json.dumps({'$schema':'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json','name':'pocket-to-infinity','version':version}).encode()
 files['mcp.json']=json.dumps({'$schema':'https://agent-plugins.org/schemas/1.0.0/mcp.schema.json','mcpServers':{'pocket-execution':v.MCP}}).encode()
 files[v.MANIFEST]=''.join(f'{hashlib.sha256(b).hexdigest()}  {n}\n' for n,b in sorted(files.items())).encode()
 with zipfile.ZipFile(path,'w',compression=zipfile.ZIP_DEFLATED) as z:
  for n,b in files.items():z.writestr(n,b)
 return hashlib.sha256(path.read_bytes()).hexdigest(),hashlib.sha256(files[v.MANIFEST]).hexdigest()
class SnapshotTests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);p=Path(self.t.name);self.original=p/'candidate.zip';self.replacement=p/'replacement.zip'
  self.pin,self.manifest=make(self.original,'1.2.3');self.other_pin,self.other_manifest=make(self.replacement,'4.5.6')
 def test_atomic_replacement_during_parse(self):
  opener=zipfile.ZipFile;swapped=[]
  def swap(source,*args,**kwargs):
   if not swapped:
    os.replace(self.replacement,self.original);swapped.append(True)
   return opener(source,*args,**kwargs)
  with patch.object(v.zipfile,'ZipFile',side_effect=swap):
   result=v.verify_archive(self.original,self.pin)
  self.assertTrue(swapped);self.assertEqual(result['archive_sha256'],self.pin)
  self.assertEqual(result['manifest_sha256'],self.manifest,'Verified digest and extracted manifest came from different archives')
  self.assertEqual(result['plugin_version'],'1.2.3')
  self.assertEqual(hashlib.sha256(self.original.read_bytes()).hexdigest(),self.other_pin)
 def test_preexisting_replacement_rejected(self):
  os.replace(self.replacement,self.original)
  with self.assertRaisesRegex(v.Refused,'Archive pin mismatch'):v.verify_archive(self.original,self.pin)
 def test_no_pin_verifies_current_snapshot_without_authenticity(self):
  r=v.verify_archive(self.original);self.assertFalse(r['external_archive_pin']);self.assertFalse(r['authenticity_proven']);self.assertEqual(r['manifest_sha256'],self.manifest)
 def test_maximum_size_bound(self):
  with patch.object(v,'MAX_FILE',self.original.stat().st_size-1):
   with self.assertRaises(v.Refused):v.verify_archive(self.original,self.pin)
 def test_symlink_refused(self):
  link=self.original.with_name('link.zip')
  try:link.symlink_to(self.original)
  except OSError:self.skipTest('Symlinks unavailable')
  with self.assertRaises(v.Refused):v.verify_archive(link,self.pin)
 def test_truncated_zip_refused_without_smoke(self):
  self.original.write_bytes(self.original.read_bytes()[:31]);h=hashlib.sha256(self.original.read_bytes()).hexdigest()
  with self.assertRaises(zipfile.BadZipFile):v.verify_archive(self.original,h)
if __name__=='__main__':unittest.main()
