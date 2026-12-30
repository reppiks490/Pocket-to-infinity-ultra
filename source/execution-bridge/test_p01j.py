import io,json,time,unittest
import pypi_stream as new
class Chunk(io.BytesIO):
 def __init__(self,raw,n):super().__init__(raw);self.n=n
 def read(self,n=-1):return super().read(min(n,self.n) if n>=0 else self.n)
def cases():
 values=['ignored','A\\B"C\n\t😀','a'*100+'😀'+'b'*100,'']
 good=[json.dumps({'info':{'name':'p','description':x,'version':'1','project_urls':{'emoji😀':'https://example.test'}}},ensure_ascii=False,separators=(',',':')).encode() for x in values]
 bad=[b'{"info":{"name":"p","description":"raw\x01x"}}',b'{"info":{"name":"p","description":"bad\\q"}}',b'{"info":{"name":"p","description":"bad\\u00Q1"}}',b'{"info":{"name":"p","description":"truncated',b'{"info":{"name":"p","description":"done"}} trailing',b'{"info":{"name":"p","description":"bad\xff"}}',b'{"info":{"name":"p","description":"done","name":"duplicate"}}']
 return good,bad
def project(impl,raw,n):
 return impl.read_pypi_info(Chunk(raw,n),['name','version','project_urls'],deadline=time.monotonic()+30)
class P01J(unittest.TestCase):
 def test_boundaries(self):
  good,bad=cases()
  for n in [1,2,3,5,17,257,65536]:
   for data in good:
    r,m=project(new,data,n);self.assertEqual(r,{k:v for k,v in json.loads(data)['info'].items() if k!='description'});self.assertEqual(m['bytes'],len(data))
   for data in bad:
    with self.subTest(n=n,data=data[:60]),self.assertRaises(new.ProjectionError):project(new,data,n)
 def test_large(self):
  data=b'{"info":{"name":"p","description":"'+b'x'*4000000+b'","version":"1"}}'
  r,m=project(new,data,65536);self.assertEqual(r,{'name':'p','version':'1'});self.assertEqual(m['bytes'],len(data));self.assertLess(m['retained_chars'],20)
if __name__=='__main__':unittest.main()
