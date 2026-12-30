import unittest
import universe_rest as u
from pocket_executor import Refused,ProviderError
WORK={'key':'/works/OL9255901W','title':'Catalog example','authors':[{'author':{'key':'/authors/OL123A'}}],'created':{'value':'2020-01-01'},'revision':2}
ED={'key':'/books/OL20944824M','title':'Catalog example','works':[{'key':'/works/OL9255901W'}],'publish_date':'1985','isbn_10':['0060418265'],'revision':4}
class OpenLibrary(unittest.TestCase):
 def test_scope(self):
  for route,args in [('openlibrary.work',{'id':'OL20944824M'}),('openlibrary.edition',{'id':'OL9255901W'}),('openlibrary.work',{'id':'../OL9255901W'}),('openlibrary.edition',{'id':'OL20944824M','url':'https://example.test'})]:
   with self.assertRaises(Refused):u.validate(route,args)
 def test_exact_work(self):
  route='openlibrary.work';args=u.validate(route,{'id':'OL9255901W'})
  self.assertEqual(u.execute(route,args,lambda *x:dict(WORK,description='omit',covers=[1]))['records'],WORK)
  for row in [dict(WORK,key='/works/OL2W'),dict(WORK,title='')]:
   with self.assertRaises(ProviderError):u.execute(route,args,lambda *x:row)
 def test_exact_edition(self):
  route='openlibrary.edition';args=u.validate(route,{'id':'OL20944824M'})
  self.assertEqual(u.execute(route,args,lambda *x:dict(ED,description='omit',covers=[1]))['records'],ED)
  for row in [dict(ED,key='/books/OL2M'),dict(ED,works=[]),dict(ED,works=[{'key':'https://evil.test/works/OL2W'}]),dict(ED,works=[{'key':'/works/OL2M'}])]:
   with self.assertRaises(ProviderError):u.execute(route,args,lambda *x:row)
if __name__=='__main__':unittest.main()
