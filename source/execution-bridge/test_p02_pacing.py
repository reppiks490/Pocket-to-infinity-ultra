import io,json,time,unittest
from unittest.mock import patch,MagicMock
import universe_rest as rest
from pocket_executor import ProviderError
class P02Pacing(unittest.TestCase):
 def test_rate_floor_and_recovery(self):
  route='ncbi.entrez_search';s=rest.PINS[route]
  a=rest.validate(route,s['sample']);origin=s['origin']
  class Response(io.BytesIO):
   headers={'content-type':'application/json'}
  body=json.dumps({'esearchresult':{'count':'1','idlist':['42']}}).encode()
  opener=MagicMock();opener.open.side_effect=lambda *a,**k:Response(body)
  with patch.object(rest,'build_opener',return_value=opener):
   rest.cooldown.pop(origin,None)
   try:
    self.assertEqual(rest.execute(route,a)['records']['count'],'1')
    with self.assertRaisesRegex(ProviderError,'busy or cooling down'):rest.execute(route,a)
    self.assertEqual(opener.open.call_count,1)
    time.sleep(.7)
    self.assertEqual(rest.execute(route,a)['records']['idlist'],['42'])
    self.assertEqual(opener.open.call_count,2)
   finally:rest.cooldown.pop(origin,None)
