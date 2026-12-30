import unittest
import universe_rest as u
from pocket_executor import Refused,ProviderError
route='openlibrary.author'
args={'id':'OL23919A'}
good={'key':'/authors/OL23919A','name':'Catalog author','revision':4}
class Author(unittest.TestCase):
 def test_scope(self):
  for bad in ({'id':'OL2W'},{'id':'../OL23919A'},{**args,'url':'https://example.test'}):
   with self.assertRaises(Refused):u.validate(route,bad)
 def test_projection(self):
  self.assertEqual(u.execute(route,u.validate(route,args),lambda *x:{**good,'bio':'omit','photos':[1],'birth_date':'omit'})['records'],good)
 def test_identity(self):
  for bad in ({**good,'key':'/authors/OL2A'},{**good,'name':' '},{**good,'name':None}):
   with self.assertRaises(ProviderError):u.execute(route,args,lambda *x:bad)
if __name__=='__main__':unittest.main()
