import http.client,io,socket,threading,time,unittest
from pypi_stream import read_pypi_info,ProjectionError
BODY=b'{"name":"package","versions":["1.0"]}'
FIELDS=['name','versions']
def local_response(length,body=BODY,delay=0,chunked=False):
 c,s=socket.socketpair()
 header=b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n'+(b'Transfer-Encoding: chunked\r\n' if chunked else b'')+(f'Content-Length: {length}\r\n'.encode() if length is not None else b'')+b'Connection: close\r\n\r\n'
 def writer():
  try:
   s.sendall(header)
   if delay:
    for x in body:s.sendall(bytes([x]));time.sleep(delay)
   else:s.sendall(body)
  except OSError:pass
  finally:s.close()
 t=threading.Thread(target=writer,daemon=True);t.start();r=http.client.HTTPResponse(c);r.begin();return c,r,t
def parse(r,deadline):return read_pypi_info(r,FIELDS,deadline=deadline,top_level=True)
class P01Transport(unittest.TestCase):
 def test_exact_content_length(self):
  c,r,t=local_response(len(BODY))
  try:self.assertEqual(parse(r,time.monotonic()+2)[0],{'name':'package','versions':['1.0']})
  finally:r.close();c.close();t.join(1)
 def test_valid_json_truncated_transport(self):
  c,r,t=local_response(len(BODY)+20)
  try:
   with self.assertRaises(ProjectionError):parse(r,time.monotonic()+2)
  finally:r.close();c.close();t.join(1)
 def test_slow_drip_absolute_deadline(self):
  c,r,t=local_response(len(BODY),delay=.035);start=time.monotonic()
  try:
   with self.assertRaises(ProjectionError):parse(r,start+.15)
   self.assertLess(time.monotonic()-start,.65)
  finally:r.close();c.close();t.join(1)
 def test_ambiguous_framing(self):
  c,r,t=local_response(len(BODY),body=b'%x\r\n'%len(BODY)+BODY+b'\r\n0\r\n\r\n',chunked=True)
  try:
   with self.assertRaises(ProjectionError):parse(r,time.monotonic()+2)
  finally:r.close();c.close();t.join(1)
 def test_chunked_without_length(self):
  c,r,t=local_response(None,body=b'%x\r\n'%len(BODY)+BODY+b'\r\n0\r\n\r\n',chunked=True)
  try:self.assertEqual(parse(r,time.monotonic()+2)[0],{'name':'package','versions':['1.0']})
  finally:r.close();c.close();t.join(1)
if __name__=='__main__':unittest.main()
