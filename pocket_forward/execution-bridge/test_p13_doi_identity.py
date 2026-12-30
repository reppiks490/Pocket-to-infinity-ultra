import unittest
from universe_rest import execute
from pocket_executor import ProviderError
DOI='10.1038/nature12373'
DATA='10.14454/qdd3-ps68'
AGENCY={'id':'crossref','label':'Crossref'}
def cases():
 for route,doi,key,fields in [('crossref.work',DOI,'DOI',{'title':['Article']}),('crossref.agency',DOI,'DOI',{'agency':AGENCY}),('datacite.doi',DATA,'doi',{'titles':[{'title':'Dataset'}]})]:
  for identity,valid in [(doi,True),(doi.upper(),True),('10.1000/other',False),(None,False),(42,False)]:
   row={**fields}; 
   if identity is not None:row[key]=identity
   yield route,doi,row,valid
 for a in (None,{}, {'id':''}, {'id':'crossref','label':' '}, 'Crossref'):
  yield 'crossref.agency',DOI,{'DOI':DOI,'agency':a},False
class TestDoiIdentity(unittest.TestCase):
 def test_source_records(self):
  for route,doi,row,valid in cases():
   with self.subTest(route=route,row=row):
    raw={'data':{'attributes':row}} if route=='datacite.doi' else {'message':row}
    if valid:self.assertEqual(execute(route,{'doi':doi},lambda *_:raw)['records'],row)
    else:
     with self.assertRaises(ProviderError):execute(route,{'doi':doi},lambda *_:raw)
if __name__=='__main__':unittest.main()
