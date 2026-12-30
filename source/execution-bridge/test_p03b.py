import unittest
from upstream_public import PINS,validate,execute
from pocket_executor import ProviderError,Refused
class P03b(unittest.TestCase):
 def test_new(self):
  for k,a in [('siemens.datasheet',{'articleNumber':'6EP3436-8SB00-0AY0','section':'output'}),('siemens.partner_find',{'name':'Actemium'}),('siemens.partners_near',{'location':'Stuttgart','country':'DE','radius_km':25})]:
   self.assertIn(k,PINS); self.assertEqual(validate(k,a).get('name',a.get('name')),a.get('name'))
 def test_invalid(self):
  for k,a in [('siemens.datasheet',{'articleNumber':'https://evil.example','section':'output'}),('siemens.partner_find',{'name':'A','limit':99}),('siemens.partners_near',{'location':'123 Private Address','radius_km':50}),('siemens.partners_near',{'location':'Stuttgart','radius_km':0}),('siemens.partner_find',{'name':'Actemium','token':'x'})]:
   with self.assertRaises(Refused):validate(k,a)
 def test_structured_provider_gates(self):
  route='siemens.partner_find'; pin=PINS[route]; a=validate(route,{'name':'Actemium','limit':1})
  class Fixture:
   def __init__(self,mode):self.mode=mode;self.calls=0
   def initialize(self):pass
   def list_tools(self):return [{'name':pin['name'],'inputSchema':pin['schema'],'outputSchema':{} if self.mode=='drift' else pin['outputSchema'],'annotations':{'readOnlyHint':self.mode!='write'}}]
   def call_tool(self,n,args):
    self.calls+=1
    return {'content':[{'type':'resource_link','uri':'https://ignored.example'}],'structuredContent':{'total':1,'partners':[{'name':'Actemium'}] if self.mode=='ok' else []}}
  for m in ('drift','write','empty'):
   f=Fixture(m)
   with self.assertRaises(ProviderError):execute(route,a,lambda _:f)
   self.assertEqual(f.calls,int(m=='empty'))
  f=Fixture('ok'); r=execute(route,a,lambda _:f)
  self.assertEqual(f.calls,1);self.assertNotIn('ignored.example',r['content'][0]['text'])
