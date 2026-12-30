import unittest
from pocket_executor import Executor
from routing import recommendation
MATRIX=[
('Check Windows filename conflicts in bundle',{},'NEEDS_INPUT'),
('Check Windows filename conflicts in bundle',{'route_arguments':{'paths':[42]}},'NEEDS_INPUT'),
('Check Windows filename conflicts in bundle then count words and characters',{'route_arguments':{'paths':['a/b']}},'AMBIGUOUS'),
('route:dev.path_portability_audit and text edit distance',{'route_arguments':{'paths':['a/b']}},'AMBIGUOUS'),
('Check Windows filename conflicts in bundle and extract checksum list',{'route_arguments':{'paths':['a/b']}},'AMBIGUOUS'),
('Do not check Windows filename conflicts in bundle',{'route_arguments':{'paths':['a/b']}},'AMBIGUOUS'),
('Send an email about Windows filename conflicts',{},'OUT_OF_SCOPE'),
('List Windows archive paths',{'route_arguments':{'paths':['a/b']}},'AMBIGUOUS'),
('Edit letters in words',{'route_arguments':{'left':'a','right':'b'}},'NO_MATCH'),
('Compare source digest records at the research observation cutoff',{'route_arguments':{'observations':[]}},'NEEDS_INPUT'),
('Public GitHub repository metadata',{'route_arguments':{'repo':'octocat/Hello-World'}},'PUBLIC_READ_NOT_SELECTED'),
('Check Windows filename conflicts in bundle',{'route_arguments':{'paths':['a/b'],'api_key':'x'}},'REFUSED')]
class Concepts(unittest.TestCase):
 def test_controls(self):
  e=Executor(lambda *a:self.fail('network'))
  for query,args,want in MATRIX:
   with self.subTest(query=query):
    r=recommendation(e,query,args);self.assertEqual(r['status'],want);self.assertIsNone(r.get('selected'));self.assertFalse(r['attempted'])
if __name__=='__main__':unittest.main()
