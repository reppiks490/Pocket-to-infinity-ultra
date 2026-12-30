import io,time,unittest
import pypi_stream as stream,universe_rest as rest
from test_p01_transport import local_response,BODY
class NewTransport(unittest.TestCase):
 def test_nonstream_truncated_json_prefix(self):
  c,r,t=local_response(len(BODY)+20)
  try:
   with self.assertRaises(stream.ProjectionError):
    getattr(stream,'read_bounded_bytes',lambda r,**kw:r.read(2_000_001))(r,deadline=time.monotonic()+2,max_bytes=2_000_000)
  finally:r.close();c.close();t.join(1)
 def test_nonstream_slow_drip_absolute_deadline(self):
  c,r,t=local_response(len(BODY),delay=.035);start=time.monotonic()
  try:
   with self.assertRaises(stream.ProjectionError):
    getattr(stream,'read_bounded_bytes',lambda r,**kw:r.read(2_000_001))(r,deadline=start+.15,max_bytes=2_000_000)
   self.assertLess(time.monotonic()-start,.65)
  finally:r.close();c.close();t.join(1)
 def test_nonstream_valid(self):
  c,r,t=local_response(len(BODY))
  try:self.assertEqual(getattr(stream,'read_bounded_bytes',lambda r,**kw:r.read(2_000_001))(r,deadline=time.monotonic()+2,max_bytes=2_000_000),BODY)
  finally:r.close();c.close();t.join(1)
 def test_selected_underflow_refused(self):
  for atom in (b'1e-999',b'-1e-999',b'0.01e-999'):
   with self.subTest(atom=atom),self.assertRaises(stream.ProjectionError):
    stream.read_pypi_info(io.BytesIO(b'{"name":"x","meta":{"n":'+atom+b'}}'),['name','meta'],deadline=time.monotonic()+2,top_level=True)
  r,_=stream.read_pypi_info(io.BytesIO(b'{"name":"x","meta":{"z":0e-999,"n":1e-300},"files":[1e-999]}'),['name','meta'],deadline=time.monotonic()+2,top_level=True)
  self.assertEqual(r['meta'],{'z':0,'n':1e-300})
 def test_reviewed_media_type(self):
  f=getattr(rest,'reviewed_json_media_type',lambda value,required=None: (required in value.lower() if required else 'json' in value.lower()))
  for x in ('application/json','Application/JSON; charset=UTF-8','application/vnd.pypi.simple.v1+json; charset=utf-8'):
   self.assertTrue(f(x))
  for x in ('text/html; marker=json','application/jsonish','application/vnd.bad+json-x','text/application/json'):
   self.assertFalse(f(x))
  self.assertTrue(f('application/vnd.npm.install-v1+json;charset=utf-8','application/vnd.npm.install-v1+json'))
  self.assertFalse(f('application/vnd.npm.install-v1+json-x','application/vnd.npm.install-v1+json'))
if __name__=='__main__':unittest.main()
