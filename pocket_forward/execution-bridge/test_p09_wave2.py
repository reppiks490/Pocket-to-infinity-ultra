import unittest
from pocket_executor import Executor
class DevWave2(unittest.TestCase):
 def test_new_routes(self):
  e=Executor(lambda *x:self.fail('network attempted'))
  for route,args,result in [
   ('dev.patch_lines',{'source':['a','b','c'],'hunks':[{'start':1,'remove':['b'],'insert':['B','x']}]},{'lines':['a','B','x','c'],'removed':1,'inserted':2}),
   ('dev.declaration_diff',{'before':[['runtime','a','^1'],['dev','b','2']], 'after':[['runtime','a','^2'],['runtime','b','2']]},{'added':[['runtime','b','2']],'removed':[['dev','b','2']],'changed':[['runtime','a','^1','^2']],'unchanged':[]}),
   ('dev.api_contract_diff',{'before':[['read','function','(id)'],['old','constant','number']], 'after':[['read','function','(id,options)'],['new','constant','string']]},{'added':['new'],'removed':['old'],'changed':['read'],'unchanged':[],'compatibility':'REVIEW_REQUIRED'})]:
   with self.subTest(route=route):
    self.assertEqual(e.run(route,args,'plan')['status'],'READY_TO_TEST');out=e.run(route,args,'execute');self.assertEqual(out['status'],'EXECUTED');self.assertEqual(out['result'],result)
 def test_unsafe_inputs_refuse(self):
  e=Executor()
  for route,args in [
   ('dev.patch_lines',{'source':['a'],'hunks':[{'start':0,'remove':['b'],'insert':['c']}]}),
   ('dev.patch_lines',{'source':['a'],'hunks':[{'start':True,'remove':[],'insert':['x']}]}),
   ('dev.patch_lines',{'source':['a'],'hunks':[{'start':0,'remove':[],'insert':['x']},{'start':0,'remove':[],'insert':['y']}]}),
   ('dev.declaration_diff',{'before':[['runtime','a','1'],['runtime','a','2']],'after':[]}),
   ('dev.api_contract_diff',{'before':[['a','type','x'],['a','function','()']],'after':[]})]:
   with self.subTest(route=route,args=args):self.assertEqual(e.run(route,args,'execute')['status'],'REFUSED')
if __name__=='__main__':unittest.main()
