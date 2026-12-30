import unittest
import universe_rest as u
from pocket_executor import Refused,ProviderError
route='gbif.dataset_metadata';args={'key':'4fa7b334-ce0d-4e88-aaae-2e0c138d049e'}
good={**args,'title':'Catalog dataset','type':'OCCURRENCE','publishingOrganizationKey':'00000000-0000-0000-0000-000000000001','deleted':None,'license':'CC_BY_4_0'}
class Dataset(unittest.TestCase):
 def test_scope(self):
  for bad in ({'key':'../dataset'},{'key':args['key'].upper()},{**args,'url':'https://example.test'}):
   with self.assertRaises(Refused):u.validate(route,bad)
 def test_projection(self):
  self.assertEqual(u.execute(route,u.validate(route,args),lambda *x:{**good,'contacts':[{'email':'omit'}],'description':'omit','occurrences':[1]})['records'],good)
 def test_identity(self):
  for row in ({**good,'key':good['publishingOrganizationKey']},{**good,'publishingOrganizationKey':'invalid'},{**good,'type':' '},{**good,'title':None}):
   with self.assertRaises(ProviderError):u.execute(route,args,lambda *x:row)
 def test_deleted_marker(self):
  r={**good,'deleted':'2020-01-01T00:00:00Z'};self.assertEqual(u.execute(route,args,lambda *x:r)['records'],r)
if __name__=='__main__':unittest.main()
