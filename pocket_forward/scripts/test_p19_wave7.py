"""Exact extracted namespace checks; no provider or host config writes."""
import hashlib, json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from test_p19_portable import VerifyTests

class TestExactDirectoryNamespace(VerifyTests):
 def test_unlisted_empty_directories_refused(self):
  for name in ('extra','source/unknown','source/empty/subdir'):
   p=self.p/name;p.mkdir(parents=True)
   with self.subTest(name=name),self.assertRaisesRegex(self.v.Refused,'Unexpected or missing directories'):
    self.v.verify_dir(self.p,self.pin)
   while p!=self.p and not any(p.iterdir()): p.rmdir();p=p.parent
  self.assertEqual(self.v.verify_dir(self.p,self.pin)['verified_files'],len(self.v.REQUIRED_FILES))
 def test_unlisted_directory_prevents_host_config(self):
  (self.p/'extra').mkdir()
  with self.assertRaises(self.v.Refused): self.v.host_config(self.p,self.pin)
 def test_walk_error_is_not_silently_ignored(self):
  walk=os.walk
  def failing(root,**kw):
   yield from walk(root,**kw)
   if kw.get('onerror'):kw['onerror'](PermissionError('fixture'))
  with patch.object(self.v.os,'walk',side_effect=failing),self.assertRaisesRegex(self.v.Refused,'Directory traversal failed'):
   self.v.verify_dir(self.p,self.pin)
 def test_manifest_listed_new_nested_directory_is_accepted(self):
  f=self.p/'docs'/'new'/'readme.txt';f.parent.mkdir(parents=True);f.write_text('fixture')
  pin=self.manifest()
  self.assertEqual(self.v.verify_dir(self.p,pin)['verified_files'],len(self.v.REQUIRED_FILES)+1)

if __name__=='__main__':unittest.main()
