import io,json,time,unittest
from pypi_stream import read_pypi_info,ProjectionError
FIELDS=['id','set_id','version','effective_time','openfda.generic_name','openfda.brand_name','openfda.product_ndc','openfda.product_type','openfda.route']
class FDAStream(unittest.TestCase):
 def parse(self,raw,limit=2,**kw):return read_pypi_info(io.BytesIO(raw),FIELDS,deadline=time.monotonic()+30,list_limit=limit,**kw)
 def test_huge_nested_projection(self):
  raw=b'{"meta":{"ignored":"'+b'x'*3000000+b'"},"results":[{"id":"1","openfda":{"generic_name":["name"],"unselected":"'+b'y'*3000000+b'"},"label_text":"'+b'z'*3000000+b'"},{"id":"2"},{"id":"3","ignored":"'+b'w'*1000+b'"}]}'
  r,m=self.parse(raw);self.assertEqual(r,[{'id':'1','openfda':{'generic_name':['name']}},{'id':'2'}]);self.assertLess(m['retained_chars'],100)
 def test_empty_and_refusals(self):
  self.assertEqual(self.parse(b'{"results":[]}')[0],[])
  for raw in [b'{}',b'{"results":{}}',b'{"results":[1]}',b'{"results":[{"id":"a","openfda":[]}]}',b'{"results":[{"id":"a","id":"b"}]}',b'{"results":[{"id":"a","openfda":{"generic_name":[],"generic_name":[]}}]}',b'{"results":[{"id":"a"},{"id":"b"},{"bad":[0,]}]}',b'{"results":[{"id":"a"}]',b'{"results":[{"id":"a"}],"tail":"\xff"}']:
   with self.subTest(raw=raw),self.assertRaises(ProjectionError):self.parse(raw)
 def test_output_and_transport_bounds(self):
  with self.assertRaises(ProjectionError):self.parse(b'{"results":[{"id":"'+b'x'*1025+b'"}]}',max_retained=1000)
  with self.assertRaises(ProjectionError):self.parse(b'{"results":[{"id":"a","label_text":"'+b'x'*1025+b'"}]}',max_bytes=1000)
 def test_interrupted_and_deadline(self):
  class Broken:
   def __init__(self):self.n=0
   def read(self,n):
    self.n+=1
    if self.n==1:return b'{"results":[{"id":"a","label_text":"'
    raise OSError('injected reset')
  with self.assertRaises(ProjectionError):read_pypi_info(Broken(),FIELDS,deadline=time.monotonic()+30,list_limit=2)
  with self.assertRaises(ProjectionError):read_pypi_info(io.BytesIO(b'{"results":[{"id":"a"}]}'),FIELDS,deadline=time.monotonic()-1,list_limit=2)
