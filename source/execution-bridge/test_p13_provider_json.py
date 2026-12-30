"""Actual transport parsing against inert local HTTP response fixtures, no network."""
import io,json,unittest
from unittest.mock import patch
from urllib.parse import urlsplit
from pocket_executor import Executor
class Response:
    status=200;headers={'Content-Type':'application/json','content-type':'application/json'}
    def __init__(self,b):self.buffer=io.BytesIO(b)
    def __enter__(self):return self
    def __exit__(self,*_):return False
    def read(self,n):return self.buffer.read(n)
class ProviderBoundary(unittest.TestCase):
    def test_provider_json(self):
        calls=[];body=b''
        class Opener:
            def open(self,req,timeout):
                calls.append(req)
                self_check.assertEqual(req.get_method(),'GET')
                self_check.assertIn(urlsplit(req.full_url).netloc,{'registry.npmjs.org','api.github.com'})
                self_check.assertIsNone(req.get_header('Authorization'))
                return Response(body)
        self_check=self; clock=[0.0]
        with patch('pocket_executor.build_opener',return_value=Opener()),patch('universe_rest.build_opener',return_value=Opener()),patch('universe_rest.time.monotonic',side_effect=lambda:clock[0]):
            e=Executor()
            for route,args,field,value in [('npm.latest',{'package':'lodash'},'name','lodash'),('github.repository',{'repo':'pallets/flask'},'full_name','pallets/flask')]:
                with self.subTest(route=route):
                    before=len(calls);body=json.dumps({field:value}).encode()
                    self.assertEqual(e.run(route,args,'plan')['status'],'READY_TO_TEST');self.assertEqual(len(calls),before)
                    alias='\\u'+format(ord(field[0]),'04x')+field[1:];f=field.encode()
                    bad=[b'{"'+f+b'":"first","'+f+b'":"second"}',
                         b'{"'+f+b'":"first","'+alias.encode()+b'":"second"}',
                         b'{"'+f+b'":1e400}',
                         b'{"'+f+b'":"\\ud800"}',
                         b'{"'+f+b'":"\xff"}',
                         b'{"'+f+b'":'+b'['*65+b'0'+b']'*65+b'}',
                         b'{"'+f+b'":"ok","ignored":['+b'0,'*262144+b'0]}',
                         b'{"'+f+b'":"ok","ignored":{"x":1,"x":2}}',
                         b'{"'+f+b'":NaN}']
                    for b in bad:
                        with self.subTest(raw=b[:80]):
                            clock[0]+=100;before=len(calls);body=(b'{"private":false,'+b[1:]) if route=='github.repository' else b;z=e.run(route,args,'execute')
                            self.assertEqual(z['status'],'PROVIDER_FAILED',z);self.assertTrue(z['attempted']);self.assertNotIn('result',z);self.assertEqual(len(calls),before+1)
                    body=json.dumps({field:value,'private':False,'description':'valid café 😀','ignored':{'nested':[1,2]}},ensure_ascii=False).encode()
                    clock[0]+=100;z=e.run(route,args,'execute');self.assertEqual(z['status'],'EXECUTED',z);self.assertTrue(z['result_sha256'])
if __name__=='__main__':unittest.main()
