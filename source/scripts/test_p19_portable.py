import importlib.util,tempfile,json,zipfile,hashlib,unittest,warnings,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
class VerifyTests(unittest.TestCase):
 def setUp(self):
  spec=importlib.util.spec_from_file_location("pocket_verify",root/"portable/Verify.py")
  self.v=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.v)
  self.t=tempfile.TemporaryDirectory();self.p=Path(self.t.name)/"Pocket With Spaces";self.p.mkdir()
  files={k:b"placeholder" for k in self.v.REQUIRED_FILES}
  files["plugin.json"]=json.dumps({"$schema":"https://agent-plugins.org/schemas/1.0.0/plugin.schema.json","name":"pocket-to-infinity","version":"0.11.0"}).encode()
  files["mcp.json"]=json.dumps({"$schema":"https://agent-plugins.org/schemas/1.0.0/mcp.schema.json","mcpServers":{"pocket-execution":self.v.MCP}}).encode()
  for k,v in files.items():
   p=self.p/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
  self.pin=self.manifest()
 def tearDown(self):self.t.cleanup()
 def manifest(self):
  m=self.p/"SHA256SUMS.txt";m.write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(self.p).as_posix()}\n" for p in sorted(self.p.rglob("*")) if p.is_file() and p!=m));return hashlib.sha256(m.read_bytes()).hexdigest()
 def test_verified_directory_and_host_config(self):
  self.assertEqual(self.v.verify_dir(self.p,self.pin)["verified_files"],len(self.v.REQUIRED_FILES))
  cfg=self.v.host_config(self.p,self.pin)["mcpServers"]["pocket-execution"]
  self.assertEqual(cfg["command"],str(Path(sys.executable).absolute()));self.assertEqual(cfg["args"],["-I","-B",str(self.p/"MCPLaunch.py")])
 def test_unpinned_host_config_refused(self):
  with self.assertRaises(self.v.Refused):self.v.host_config(self.p,None)
 def test_tamper_and_manifest_substitution(self):
  (self.p/"Launch.py").write_text("altered")
  with self.assertRaises(self.v.Refused):self.v.verify_dir(self.p,self.pin)
  self.manifest()
  with self.assertRaises(self.v.Refused):self.v.verify_dir(self.p,self.pin)
 def test_unexpected_file_and_manifest_unsafe_name(self):
  (self.p/"extra.py").write_text("x")
  with self.assertRaises(self.v.Refused):self.v.verify_dir(self.p,self.pin)
  (self.p/"extra.py").unlink();m=self.p/"SHA256SUMS.txt";m.write_text(m.read_text()+"0"*64+"  ../escape\n")
  with self.assertRaises(self.v.Refused):self.v.verify_dir(self.p)
 def test_manifest_duplicate_case_and_windows_alias(self):
  m=self.p/"SHA256SUMS.txt";m.write_text(m.read_text()+"0"*64+"  launch.py\n")
  with self.assertRaises(self.v.Refused):self.v.verify_dir(self.p)
  for name in ("CON.txt","a/../b","a\\b","a//b","C:/x","a/aux.txt","a/abc."):
   with self.subTest(name=name),self.assertRaises(self.v.Refused):self.v.safe_name(name)
 def test_directory_symlink_refused(self):
  link=self.p/"symlink"
  try:link.symlink_to(self.p/"Launch.py")
  except OSError:self.skipTest("Symlink unsupported")
  with self.assertRaises(self.v.Refused):self.v.verify_dir(self.p)
 def test_mcp_manifest_command_injection_refused(self):
  f=self.p/"mcp.json";d=json.loads(f.read_text());d["mcpServers"]["pocket-execution"]["command"]="sh";f.write_text(json.dumps(d));pin=self.manifest()
  with self.assertRaises(self.v.Refused):self.v.verify_dir(self.p,pin)
 def test_archive_unsafe_paths_duplicates_and_symlink(self):
  z=Path(self.t.name)/"bad.zip"
  for n in ("../escape","C:/x","a\\b","NUL.txt"):
   with zipfile.ZipFile(z,"w") as out:out.writestr(n,b"x")
   with self.assertRaises(self.v.Refused):self.v.verify_archive(z)
  with warnings.catch_warnings():
   warnings.simplefilter("ignore")
   with zipfile.ZipFile(z,"w") as out:out.writestr("same",b"x");out.writestr("same",b"y")
  with self.assertRaises(self.v.Refused):self.v.verify_archive(z)
  with zipfile.ZipFile(z,"w") as out:
   info=zipfile.ZipInfo("link");info.create_system=3;info.external_attr=(0o120777<<16);out.writestr(info,b"target")
  with self.assertRaises(self.v.Refused):self.v.verify_archive(z)
 def test_valid_archive_and_unpinned_smoke(self):
  z=Path(self.t.name)/"candidate.zip"
  with zipfile.ZipFile(z,"w",compression=zipfile.ZIP_DEFLATED) as out:
   for p in self.p.rglob("*"):
    if p.is_file():out.write(p,p.relative_to(self.p).as_posix())
  self.assertEqual(self.v.verify_archive(z)["verified_files"],len(self.v.REQUIRED_FILES))
  with self.assertRaises(self.v.Refused):self.v.verify_archive(z,smoke_test=True)
  with self.assertRaises(self.v.Refused):self.v.verify_archive(z,desktop_test=True)
 def test_archive_wrong_pin_refuses_before_smoke(self):
  z=Path(self.t.name)/"candidate.zip"
  with zipfile.ZipFile(z,"w",compression=zipfile.ZIP_DEFLATED) as out:
   for p in self.p.rglob("*"):
    if p.is_file():out.write(p,p.relative_to(self.p).as_posix())
  with self.assertRaisesRegex(self.v.Refused,"Archive pin mismatch"):self.v.verify_archive(z,"0"*64,desktop_test=True)
 def test_hardlink_and_duplicate_json_refused(self):
  import os
  h=self.p/"alias"
  try:os.link(self.p/"Launch.py",h)
  except OSError:self.skipTest("Hardlink unavailable")
  with self.assertRaises(self.v.Refused):self.v.verify_dir(self.p)
  h.unlink()
  with self.assertRaises(self.v.Refused):self.v.decode('{"x":1,"x":2}')
