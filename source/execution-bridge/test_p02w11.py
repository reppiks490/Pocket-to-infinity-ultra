import unittest,json,copy
from pathlib import Path
from pocket_executor import Executor,Refused,ProviderError
import universe_rest as rest
DATA=json.loads(Path(__file__).with_name('p02w11-observed-projections.json').read_text())
class P02w11(unittest.TestCase):
 def test_observed_replays(self):
  e=Executor(lambda *a:self.fail("Unexpected network"))
  for c in DATA:
   with self.subTest(c['route']):
    r,a,records=c['route'],c['args'],c['records'];p=rest.PINS[r];v=rest.validate(r,a)
    body={p['pointer'][1:]:records}
    self.assertEqual(e.run(r,a,'plan')['status'],'READY_TO_TEST')
    self.assertEqual(rest.execute(r,v,lambda *_:body)['records'],records)
    with self.assertRaises(Refused):rest.validate(r,{**a,'limit':0})
    with self.assertRaises(Refused):rest.validate(r,{**a,'url':'https://example.invalid'})
    with self.assertRaises(ProviderError):rest.execute(r,v,lambda *_:{"wrong":[]})
    altered=copy.deepcopy(body);first=altered[p['pointer'][1:]][0]
    first.pop(next(iter(first)))
    # exact replay projection must reject a missing required identity field
    with self.assertRaises(ProviderError):rest.execute(r,v,lambda *_:altered)
if __name__=='__main__':unittest.main()
