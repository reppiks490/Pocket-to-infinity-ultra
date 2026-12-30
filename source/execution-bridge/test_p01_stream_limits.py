import io,json,time,unittest
from pypi_stream import read_pypi_info, ProjectionError
class Chunk(io.BytesIO):
 def read(self,n):return super().read(min(n,97))
class StreamLimits(unittest.TestCase):
 def run_parse(self,raw,**kw):
  return read_pypi_info(Chunk(raw),['name','meta'],deadline=time.monotonic()+15,top_level=True,**kw)
 def test_exact_integer(self):
  for token in ('9007199254740993','-9007199254740993','9.007199254740993e15'):
   with self.subTest(token=token),self.assertRaises(ProjectionError):
    self.run_parse(('{"name":"x","meta":{"n":'+token+'}}').encode())
  for token in ('9007199254740991','-9007199254740991','1.5','1e-15'):
   raw=('{"name":"x","meta":{"n":'+token+'}}').encode()
   self.assertEqual(self.run_parse(raw)[0],json.loads(raw))
 def test_projected_key_table_budget(self):
  raw=json.dumps({'name':'x',**{str(i)+'k'*1024:None for i in range(2200)}}).encode()
  self.assertGreater(len(raw),2_000_000)
  with self.assertRaises(ProjectionError):self.run_parse(raw)
 def test_large_discarded_value_allowed(self):
  raw=b'{"name":"x","files":[{"ignored":"'+b'x'*3_000_000+b'"}]}'
  got,m=self.run_parse(raw);self.assertEqual(got,{'name':'x'});self.assertLess(m['retained_chars'],20)
 def test_surrogate_projected_key(self):
  with self.assertRaises(ProjectionError):self.run_parse(b'{"name":"x","\\ud800":null}')
 def test_utf8_bom_and_truncation(self):
  for raw in (b'\xef\xbb\xbf{"name":"x"}',b'{"name":"x","files":[',b'{"name":"x","files":["\xc3'):
   with self.assertRaises(ProjectionError):self.run_parse(raw)
if __name__=='__main__':unittest.main()
