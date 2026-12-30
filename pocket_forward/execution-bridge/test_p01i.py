import http.client,socket,threading,time,unittest
from pypi_stream import read_bounded_bytes,read_pypi_info,ProjectionError
BODY=b'{"name":"package","versions":["1.0"]}'
def wire(headers,body=BODY):
 c,s=socket.socketpair()
 def send():
  try:s.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nConnection: close\r\n'+headers+b'\r\n'+body)
  finally:s.close()
 t=threading.Thread(target=send,daemon=True);t.start();r=http.client.HTTPResponse(c);r.begin();return c,r,t
def check(headers,body,stream):
 c,r,t=wire(headers,body)
 try:return read_pypi_info(r,['name','versions'],deadline=time.monotonic()+2,top_level=True)[0] if stream else read_bounded_bytes(r,deadline=time.monotonic()+2,max_bytes=2000000)
 finally:r.close();c.close();t.join(1)
class P01I(unittest.TestCase):
 def test_unsupported_framing(self):
  for h in [b'Transfer-Encoding: gzip\r\n',b'Transfer-Encoding: identity\r\n',b'Transfer-Encoding: chunked, gzip\r\n',b'Content-Encoding: mystery\r\n',b'Content-Encoding: gzip\r\n']:
   for stream in (False,True):
    with self.subTest(header=h,stream=stream),self.assertRaises(ProjectionError):check(h,BODY,stream)
 def test_valid_framing(self):
  for stream in (False,True):
   for h,b in [(b'',BODY),(b'Content-Encoding: identity\r\n',BODY),(b'Transfer-Encoding: chunked\r\n',b'%x\r\n'%len(BODY)+BODY+b'\r\n0\r\n\r\n')]:
    self.assertEqual(check(h,b,stream),{'name':'package','versions':['1.0']} if stream else BODY)
if __name__=='__main__':unittest.main()
