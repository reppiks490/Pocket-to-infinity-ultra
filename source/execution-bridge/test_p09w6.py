"""Independent Node OpenSSL digest and strongest-token reference cases."""
import json, pathlib, unittest
from pocket_executor import Executor
class SRI(unittest.TestCase):
 def test_reference_cases(self):
  d=json.loads((pathlib.Path(__file__).resolve().parents[1]/'p09w6-reference.json').read_text());e=Executor(lambda *x:self.fail('network'))
  for route,args,want in d['matrix']:
   with self.subTest(route=route,size=len(args.get('bytes_base64',''))):
    r=e.run(route,args,'execute');self.assertEqual(r['status'],'EXECUTED');self.assertEqual(r['result'],want)
  for route,args in d['neg']:
   with self.subTest(route=route):self.assertEqual(e.run(route,args,'execute')['status'],'REFUSED')
if __name__=='__main__':unittest.main()
