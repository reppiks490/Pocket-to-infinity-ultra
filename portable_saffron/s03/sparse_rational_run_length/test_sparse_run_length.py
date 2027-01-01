import unittest
from sparse_run_length import sparse
class Tests(unittest.TestCase):
 def test_gap(self):
    r=sparse({'positions':[{'value':'1'},{},{'value':'1'},{'value':'2'},{'value':'2'}]})
    self.assertEqual(r['observed_runs'],[dict(start=0,end=1,length=1,value='1'),dict(start=2,end=3,length=1,value='1'),dict(start=3,end=5,length=2,value='2')])
    self.assertEqual((r['known_adjacent_edges'],r['known_transitions'],r['full_transition_count'],r['observed_run_count'],r['full_run_count']), (2,1,None,3,None))
    self.assertEqual(r['adjacent_coverage'],'1/2')
 def test_states(self):
    r=sparse({'positions':[{}, {'value':None},{'value':' '},{'value':True},{'value':'-0'}]})
    self.assertEqual(r['counts'],dict(absent=1,null=1,blank=1,invalid=1,observed=1))
    self.assertEqual(r['known_transitions'],None);self.assertEqual(r['observed_runs'][0]['value'],'0')
 def test_complete(self):
    r=sparse({'positions':[{'value':'1'},{'value':'2/2'},{'value':'0'}]})
    self.assertEqual((r['full_run_count'],r['full_transition_count'],r['full_run_fraction'],r['known_transitions']), (2,1,'2/3',1))
 def test_no_observations(self):
    r=sparse({'positions':[{}]*256})
    self.assertEqual((r['observed_count'],r['observed_runs'],r['known_transitions'],r['observed_run_count'],r['longest_observed_run']), (0,[],None,None,None))
    self.assertEqual(r['adjacent_coverage'],'0')
 def test_single(self):
    r=sparse({'positions':[{'value':'0'}]})
    self.assertEqual(r['full_transition_count'],0);self.assertIsNone(r['known_transitions']);self.assertIsNone(r['adjacent_coverage'])
 def test_refusal(self):
    for a in ([],[{}]*257,[None],[{'extra':1}]):
      with self.assertRaises(ValueError):sparse({'positions':a})
