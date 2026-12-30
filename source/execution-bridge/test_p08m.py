import unittest
import universe_rest as u
from pocket_executor import Refused,ProviderError
route='openlibrary.work_editions';args={'id':'OL45804W','limit':2}
a={'key':'/books/OL2M','title':'Catalog edition','works':[{'key':'/works/OL45804W'}],'isbn_13':['9780142410349']}
b={**a,'key':'/books/OL3M'}
class Editions(unittest.TestCase):
 def test_scope(self):
  for bad in ({'id':'OL2A'},{'id':'../OL45804W'},{**args,'url':'https://example.test'},{**args,'limit':11}):
   with self.assertRaises(Refused):u.validate(route,bad)
 def test_projection(self):
  self.assertEqual(u.execute(route,u.validate(route,args),lambda *x:{'entries':[{**a,'description':'omit','covers':[1]},b,{**a,'key':'/books/OL4M'}]})['records'],[a,b])
 def test_identity(self):
  for rows in ([{**a,'key':'/books/OL2W'}],[{**a,'works':[{'key':'/works/OL2W'}]}],[{**a,'works':[]}],[{**a,'title':' '}],[a,a]):
   with self.assertRaises(ProviderError):u.execute(route,args,lambda *x:{'entries':rows})
 def test_empty(self):self.assertEqual(u.execute(route,args,lambda *x:{'entries':[]})['records'],[])
if __name__=='__main__':unittest.main()
