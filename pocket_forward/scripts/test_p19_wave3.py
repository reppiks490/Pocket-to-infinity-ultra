import importlib.util,unittest,tempfile,zipfile,stat
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('verify',root/'portable/Verify.py')
V=importlib.util.module_from_spec(spec);spec.loader.exec_module(V)
class TestPortableNamespace(unittest.TestCase):
 def test_reserved_device_base_before_extension(self):
  for n in ['CON .txt','AUX  .dat','COM1 .x','dir/LPT9 .txt']:
   with self.subTest(n=n),self.assertRaises(V.Refused):V.safe_name(n)
  self.assertEqual(V.safe_name('dir/normal name.txt'),'dir/normal name.txt')
 def test_case_alias_ancestor_rejected_before_extraction(self):
  with self.assertRaisesRegex(V.Refused,'[Cc]ase'):V.preflight_entries([zipfile.ZipInfo('Root/one'),zipfile.ZipInfo('root/two')])
 def test_file_directory_conflict_both_orders(self):
  for names in [['a','a/b'],['a/b','a']]:
   with self.subTest(names=names),self.assertRaisesRegex(V.Refused,'[Cc]onflict'):V.preflight_entries([zipfile.ZipInfo(n) for n in names])
 def test_nested_case_alias(self):
  with self.assertRaisesRegex(V.Refused,'[Cc]ase'):V.preflight_entries([zipfile.ZipInfo('a/B/file'),zipfile.ZipInfo('a/b/other')])
 def test_null_sanitized_name_refused(self):
  info=zipfile.ZipInfo('a\0b');self.assertEqual(info.filename,'a')
  with self.assertRaises(V.Refused):V.preflight_entries([info])
 def test_valid_namespace(self):
  self.assertEqual(len(V.preflight_entries([zipfile.ZipInfo('a/B/file'),zipfile.ZipInfo('a/B/other'),zipfile.ZipInfo('c') ])),3)
 def test_reparse_point_simulated_metadata(self):
  flag=getattr(stat,'FILE_ATTRIBUTE_REPARSE_POINT',0x400)
  for mode in [stat.S_IFREG,stat.S_IFDIR]:
   self.assertFalse(V.safe_stat(SimpleNamespace(st_mode=mode,st_file_attributes=flag)))
   self.assertTrue(V.safe_stat(SimpleNamespace(st_mode=mode,st_file_attributes=0)))
  self.assertFalse(V.safe_stat(SimpleNamespace(st_mode=stat.S_IFLNK)))
 def test_real_bad_archives_never_open_members(self):
  with tempfile.TemporaryDirectory() as d:
   z=Path(d)/'fixture.zip'
   for names in [['Root/a','root/b'],['a','a/b'],['a/b','a']]:
    with zipfile.ZipFile(z,'w') as f:
     for n in names:f.writestr(n,b'inert')
    with patch.object(zipfile.ZipFile,'open',side_effect=AssertionError('Unexpected member read')):
     with self.assertRaises(V.Refused):V.verify_archive(z)
   with zipfile.ZipFile(z,'w') as f:f.writestr('abc',b'inert')
   z.write_bytes(z.read_bytes().replace(b'abc',b'a\0c'))
   with patch.object(zipfile.ZipFile,'open',side_effect=AssertionError('Unexpected member read')):
    with self.assertRaises(V.Refused):V.verify_archive(z)
if __name__=='__main__':unittest.main()
