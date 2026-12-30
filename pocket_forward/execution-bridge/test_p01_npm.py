import io,json,time,unittest
from pypi_stream import read_pypi_info,ProjectionError
from pocket_executor import Executor
from universe_rest import PINS,validate,execute
class Chunks(io.BytesIO):
 def read(self,n):return super().read(min(n,31))
def parse(raw,**kw):return read_pypi_info(Chunks(raw),['name','dist-tags','modified','versions'],deadline=time.monotonic()+15,npm_index=True,**kw)
def doc(versions=None):return {'name':'package','dist-tags':{'latest':'1.0.0'},'modified':'2026-12-28T00:00:00Z','versions':versions or {'1.0.0':{},'0.1.0-beta.1':{}}}
class NpmIndex(unittest.TestCase):
 def test_large_and_exact_projection(self):
  data=doc({'1.0.0':{'discarded':'x'*3_000_000},'0.1.0-beta.1':{}});raw=json.dumps(data).encode()
  r,m=read_pypi_info(io.BytesIO(raw),['name','dist-tags','modified','versions'],deadline=time.monotonic()+15,npm_index=True)
  self.assertEqual(r,{**data,'versions':sorted(data['versions'])});self.assertGreater(m['bytes'],2_000_000);self.assertLess(m['retained_chars'],200)
 def test_invalid_shapes_duplicates_truncation(self):
  for raw in [b'{"name":"package","dist-tags":{"latest":"1.0.0"},"versions":{"1.0.0":{},"1.0.0":{}}}',b'{"name":"package","dist-tags":{"latest":"1.0.0"},"versions":{"1.0.0":0}}',b'{"name":"package","dist-tags":{"latest":"1.0.0"},"versions":[]}',b'{"name":"package","dist-tags":{"latest":"1.0.0"},"versions":{"1.0.0":{"bad":[1,]}}}',b'{"name":"package","dist-tags":{"latest":"2.0.0"},"versions":{"1.0.0":{}}}',b'{"name":"package","dist-tags":{"latest":"1.0.0"},"versions":{"../x":{}}}',b'{"name":"package","dist-tags":{"latest":"1.0.0"},"versions":{"1.0.0":{}}']:
   with self.subTest(raw=raw),self.assertRaises(ProjectionError):parse(raw)
 def test_route_contract_scope_and_id(self):
  e=Executor();self.assertEqual(e.run('npm.release_index',{'package':'@scope/pkg'},'plan')['status'],'READY_TO_TEST')
  self.assertEqual(e.run('npm.release_index',{'package':'../pkg'},'plan')['status'],'REFUSED')
  self.assertEqual(e.run('npm.release_index',{'package':'package','token':'x'},'plan')['status'],'REFUSED')
  a=validate('npm.release_index',{'package':'package'});r=execute('npm.release_index',a,lambda u,h:doc());self.assertEqual(r['records']['versions'],['0.1.0-beta.1','1.0.0'])
  from pocket_executor import ProviderError
  with self.assertRaises(ProviderError):execute('npm.release_index',a,lambda u,h:{**doc(),'name':'wrong'})
if __name__=='__main__':unittest.main()
