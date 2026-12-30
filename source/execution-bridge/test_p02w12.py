import unittest,copy
from pocket_executor import ProviderError,Refused
import universe_rest as rest
A='bankcanada.series_metadata';B='bankcanada.series_historical'
class BankCanada(unittest.TestCase):
 def test_metadata(self):
  a=rest.validate(A,rest.PINS[A]['sample']);name=a['series']
  raw={'seriesDetails':{'name':name,'label':'Fixture label','description':'Fixture description','other':'must not leak'}}
  seen=[];r=rest.execute(A,a,lambda url,accept:(seen.append(url) or raw))
  self.assertEqual(r['records'],{'name':name,'label':'Fixture label','description':'Fixture description'});self.assertEqual(seen,[rest.PINS[A]['origin']+'/valet/series/'+name+'/json'])
  for field in ['name','label','description']:
   q=copy.deepcopy(raw);q['seriesDetails'].pop(field)
   with self.assertRaises(ProviderError):rest.execute(A,a,lambda *z:q)
 def test_history(self):
  a=rest.validate(B,rest.PINS[B]['sample']);name=a['series']
  raw={'seriesDetail':{name:{'label':'Fixture label','description':'Fixture description','other':'never copied'}},'observations':[{'d':a['start'],name:{'v':'0.0000'}},{'d':a['end'],name:{'v':None}}]}
  r=rest.execute(B,a,lambda *z:raw)
  self.assertEqual([x['source_value'] for x in r['records']],['0.0000',None]);self.assertEqual(r['returned_count'],2)
  for i in range(7):
   q=copy.deepcopy(raw)
   if i==0:q['seriesDetail']={}
   elif i==1:q['observations'][0]['d']='2020-01-01'
   elif i==2:q['observations'][0][name]={}
   elif i==3:q['observations'][0][name]['v']='bogus'
   elif i==4:q['observations'][0][name]['v']=0
   elif i==5:q['observations'][1]['d']=a['start']
   else:q['observations'][0][name]['v']='1e9999'
   with self.subTest(i=i),self.assertRaises(ProviderError):rest.execute(B,a,lambda *z:q)
  q=copy.deepcopy(raw);q['observations']=[]
  self.assertEqual(rest.execute(B,a,lambda *z:q)['returned_count'],0)
 def test_arguments(self):
  a=rest.PINS[B]['sample']
  for changes in [{'start':'2024-02-30'},{'end':'2024-01-22'},{'start':'2024-01-06'},{'series':'https://example.org'},{'limit':15},{'token':'x'}]:
   with self.subTest(changes=changes),self.assertRaises(Refused):rest.validate(B,{**a,**changes})
