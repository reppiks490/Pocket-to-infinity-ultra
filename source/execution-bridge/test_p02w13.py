import unittest,copy
from pocket_executor import Refused,ProviderError
import universe_rest as rest
A='statcan.changed_tables';B='statcan.table_csv_locator'
class StatCan(unittest.TestCase):
 def test_release(self):
  a=rest.validate(A,rest.PINS[A]['sample']);row={'responseStatusCode':0,'productId':14100287,'releaseTime':a['date']+'T08:30','ignored':'omit'}
  for obj in [[row],[[row]],[]]:
   z=rest.execute(A,a,lambda *q:{'status':'SUCCESS','object':obj});self.assertEqual(z['returned_count'],0 if not obj else 1);self.assertEqual(z['source_attribution'],'Statistics Canada')
   if obj:self.assertEqual(z['records'],[{k:row[k] for k in ['productId','releaseTime']}])
  for q in [{'status':'FAILURE','object':[row]},{'status':'SUCCESS','object':[{}]},{'status':'SUCCESS','object':[{**row,'releaseTime':'2000-01-01T08:30'}]},{'status':'SUCCESS','object':[{**row,'responseStatusCode':1}]}]:
   with self.assertRaises(ProviderError):rest.execute(A,a,lambda *z:q)
  with self.assertRaises(Refused):rest.validate(A,{**a,'date':'2024-02-30'})
 def test_locator(self):
  for lang,code in [('en','eng'),('fr','fra')]:
   a=rest.validate(B,dict(product_id=14100287,language=lang));seen=[]
   link=f'https://www150.statcan.gc.ca/n1/tbl/csv/14100287-{code}.zip'
   z=rest.execute(B,a,lambda url,accept:(seen.append(url) or {'status':'SUCCESS','object':link}))
   self.assertEqual(z['records']['download_url'],link);self.assertEqual(len(seen),1);self.assertIn('/getFullTableDownloadCSV/',seen[0])
   for wrong in [link.replace('14100287','14100288'),link.replace('https://','http://'),link+'?x=1']:
    with self.assertRaises(ProviderError):rest.execute(B,a,lambda *z:{'status':'SUCCESS','object':wrong})
