import io,json,time,unittest
import pypi_stream as p
from security_boundary import parse_provider_json
class Chunk(io.BytesIO):
 def __init__(self,b,n):super().__init__(b);self.n=n
 def read(self,n=-1):return super().read(min(n,self.n) if n>=0 else self.n)
GOOD=[b'{"name":"ok","ignored":"\\ud83d\\ude00"}',b'{"name":"ok","ignored":{"\\udbff\\udfff":"\\u00e9"}}',b'{"name":"ok","ignored":"\\\\ud800"}','{"name":"ok","ignored":"😀"}'.encode()]
BAD=[b'{"name":"ok","ignored":"\\ud800"}',b'{"name":"ok","ignored":"\\udc00"}',b'{"name":"ok","ignored":"\\ud800x"}',b'{"name":"ok","ignored":"\\ud800\\n"}',b'{"name":"ok","ignored":"\\ud800\\u0041"}',b'{"name":"ok","ignored":"\\ud800\\ud800"}',b'{"name":"ok","ignored":{"\\udc00":1}}',b'{"name":"ok","ignored":["\\ud800",1]}']
class P01L(unittest.TestCase):
 def test_strict_oracle_and_boundaries(self):
  for raw in GOOD:
   self.assertEqual(parse_provider_json(raw)['name'],'ok')
   for n in (1,2,3,7,31,65536):self.assertEqual(p.read_pypi_info(Chunk(raw,n),['name'],deadline=time.monotonic()+2,top_level=True)[0],{'name':'ok'})
  for raw in BAD:
   with self.assertRaises(ValueError):parse_provider_json(raw)
   for n in (1,2,3,7,31,65536):
    with self.subTest(raw=raw,n=n),self.assertRaises(p.ProjectionError):p.read_pypi_info(Chunk(raw,n),['name'],deadline=time.monotonic()+2,top_level=True)
 def test_early_refusal_before_closing(self):
  x=p.ProjectedJSON(['name'],top_level=True)
  with self.assertRaises(p.ProjectionError):x.feed('{"name":"ok","ignored":"\\ud800x')
 def test_selected_escape_pair(self):
  raw=b'{"name":"\\ud83d\\ude00","ignored":"safe"}'
  self.assertEqual(p.read_pypi_info(Chunk(raw,1),['name'],deadline=time.monotonic()+2,top_level=True)[0],{'name':'😀'})
if __name__=='__main__':unittest.main()
