import io,time,unittest,json
from unittest.mock import patch
import pypi_stream as p
class Oversized(io.BytesIO):
 def read(self,n=-1):return super().read()
raw=b'{"name":"ok","ignored":"'+b'x'*200000+b'","meta":{"x":2}}'
class Deadline(unittest.TestCase):
 def test_finishing_deadline(self):
  real=p.ProjectedJSON.finish
  clock=[0]
  def finish(self):
   result=real(self);clock[0]=2;return result
  with patch.object(p.ProjectedJSON,'finish',finish),patch.object(p.time,'monotonic',lambda:clock[0]):
   with self.assertRaisesRegex(p.ProjectionError,'deadline'):p.read_pypi_info(io.BytesIO(raw),['name'],deadline=1,top_level=True)
 def test_oversize_chunk_bound_and_complete_value(self):
  real=p.ProjectedJSON.feed;lengths=[]
  def feed(self,text):lengths.append(len(text));return real(self,text)
  with patch.object(p.ProjectedJSON,'feed',feed):
   r,m=p.read_pypi_info(Oversized(raw),['name','meta'],deadline=time.monotonic()+2,top_level=True)
  self.assertEqual(r,{k:json.loads(raw)[k] for k in ('name','meta')});self.assertEqual(m['bytes'],len(raw));self.assertLessEqual(max(lengths),65536)
 def test_mid_chunk_deadline(self):
  real=p.ProjectedJSON.feed;clock=[0];calls=[]
  def feed(self,text):
   calls.append(len(text));real(self,text);clock[0]=2
  with patch.object(p.ProjectedJSON,'feed',feed),patch.object(p.time,'monotonic',lambda:clock[0]):
   with self.assertRaisesRegex(p.ProjectionError,'deadline'):p.read_pypi_info(Oversized(raw),['name'],deadline=1,top_level=True)
  self.assertEqual(calls,[65536])
if __name__=='__main__':unittest.main()
