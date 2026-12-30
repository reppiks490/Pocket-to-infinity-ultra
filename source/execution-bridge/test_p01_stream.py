import io,json,time,unittest
from pypi_stream import read_pypi_info,ProjectionError
FIELDS=["name","version","summary","requires_dist","project_urls","license"]
class Chunks(io.BytesIO):
 def __init__(self,data,step):super().__init__(data);self.step=step
 def read(self,n=-1):return super().read(min(n,self.step))
class P01(unittest.TestCase):
 def parse(self,v,chunk=7,**kw):
  return read_pypi_info(Chunks(v,chunk),FIELDS,deadline=time.monotonic()+15,**kw)
 def test_large_skip_late_info(self):
  data=b'{"releases":{"x":[{"description":"'+b'x'*3_000_000+b'"}]},"info":{"name":"numpy","version":"2.0","requires_dist":null,"project_urls":{"Docs":"https://docs.example.org"}},"tail":[]}'
  result,metrics=self.parse(data,32768)
  self.assertEqual(result,{"name":"numpy","version":"2.0","requires_dist":None,"project_urls":{"Docs":"https://docs.example.org"}})
  self.assertGreater(metrics["bytes"],2_000_000);self.assertLess(metrics["retained_chars"],1000)
 def test_unicode_chunks_and_escaped_quotes(self):
  raw=json.dumps({"info":{"name":"x","summary":'café 😀 backslash \\ quote "',"license":None},"ignored":["é",{"nested":[True,1e-15]}]},ensure_ascii=False).encode()
  for chunk in (1,2,3,7,8192):
   result,_=self.parse(raw,chunk);self.assertEqual(result,json.loads(raw)["info"])
 def test_skipped_data_must_be_valid(self):
  for raw in [b'{"info":{"name":"x"},"tail":[1,]}',b'{"info":{"name":"x"},"tail":"bad\\q"}',b'{"info":{"name":"x"},"tail":01}',b'{"info":{"name":"x"},"tail":tru}',b'{"info":{"name":"x"},"tail":{}',b'{"info":{"name":"x"}} trailing',b'{"info":{"name":"x"},"tail":"\xff"}']:
   with self.subTest(raw=raw),self.assertRaises(ProjectionError):self.parse(raw)
 def test_duplicate_selected_path(self):
  for raw in [b'{"info":{"name":"x"},"info":{"name":"y"}}',b'{"info":{"name":"x","name":"y"}}',b'{"info":{"name":"x","project_urls":{"k":"a","k":"b"}}}']:
   with self.assertRaises(ProjectionError):self.parse(raw)
 def test_missing_or_invalid_info(self):
  for raw in [b'[]',b'{"info":[]}',b'{"info":{"unknown":"x"}}',b'{"x":{}}']:
   with self.assertRaises(ProjectionError):self.parse(raw)
 def test_unsafe_selected_unicode_nonfinite(self):
  for raw in [b'{"info":{"name":"\\ud800"}}',b'{"info":{"name":1e999}}']:
   with self.assertRaises(ProjectionError):self.parse(raw)
 def test_hard_bounds(self):
  with self.assertRaises(ProjectionError):self.parse(b'{"info":{"name":"'+b'x'*1025+b'"}}',max_retained=1000)
  with self.assertRaises(ProjectionError):self.parse(b'{"info":{"name":"x"},"tail":"'+b'x'*2000+b'"}',max_bytes=1000)
  with self.assertRaises(ProjectionError):self.parse(b'{"info":{"name":"x"},"tail":'+b'['*70+b'0'+b']'*70+b'}')
  with self.assertRaises(ProjectionError):read_pypi_info(io.BytesIO(b'{"info":{"name":"x"}}'),FIELDS,deadline=time.monotonic()-1)
 def test_interrupted_stream(self):
  class Interrupted:
   def read(self,n):raise OSError("injected reset")
  with self.assertRaises(ProjectionError):read_pypi_info(Interrupted(),FIELDS,deadline=time.monotonic()+15)
