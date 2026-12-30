import io,json,time,unittest
from pypi_stream import read_pypi_info,ProjectionError
class Index(unittest.TestCase):
 def parse(self,raw,**kw):return read_pypi_info(io.BytesIO(raw),['name','versions','meta'],deadline=time.monotonic()+30,top_level=True,**kw)
 def test_large(self):
  raw=b'{"files":[{"ignored":"'+b'x'*3000000+b'"}],"name":"numpy","versions":["1.0","2.0"],"meta":{"api-version":"1.4"}}'
  r,m=self.parse(raw);self.assertEqual(r,{'name':'numpy','versions':['1.0','2.0'],'meta':{'api-version':'1.4'}});self.assertLess(m['retained_chars'],100)
 def test_invalid(self):
  for raw in [b'[]',b'{"name":"x","files":[1,]}',b'{"name":"x","name":"y"}',b'{"name":"x","meta":{"v":1,"v":2}}',b'{"files":[]}']:
   with self.subTest(raw=raw),self.assertRaises(ProjectionError):self.parse(raw)
 def test_bounds(self):
  with self.assertRaises(ProjectionError):self.parse(b'{"name":"x","versions":["'+b'x'*1025+b'"]}',max_retained=1000)
  with self.assertRaises(ProjectionError):self.parse(b'{"name":"x","files":["'+b'x'*1025+b'"]}',max_bytes=1000)
