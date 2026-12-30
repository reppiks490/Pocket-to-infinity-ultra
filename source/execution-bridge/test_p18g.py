import unittest
from unittest.mock import patch
from pocket_executor import Executor,Route
from routing import recommendation,_route_terms
from test_routing_v4 import MATRIX
from test_routing_v5 import MATRIX as M5
class CacheControls(unittest.TestCase):
 def setUp(self):self.e=Executor(lambda *x:self.fail("provider"))
 def test_bounded_no_queries(self):
  _route_terms.cache_clear()
  for q,o,_,_ in MATRIX:recommendation(self.e,q,o)
  first=_route_terms.cache_info()
  for i in range(20):recommendation(self.e,"unique neutral fixture "+str(i),{})
  second=_route_terms.cache_info();self.assertEqual(first.currsize,second.currsize);self.assertLessEqual(second.currsize,8192)
  for i in range(9000):_route_terms("inert."+str(i),"fixture description",())
  self.assertEqual(_route_terms.cache_info().currsize,8192)
 def test_dynamic_description_and_alias_change(self):
  def noop(a,h):return {}
  e=Executor(lambda *x:self.fail("network"),approved_bindings={'demo.route':Route('custom alphabetic description','fixture','local_compute',noop,lambda a:a)})
  r=recommendation(e,'custom alphabetic description',{});self.assertEqual(r['candidates'][0]['route'],'demo.route')
  with patch.dict('routing.ALIASES',{'demo.route':['new distinctive alias']}):
   r=recommendation(e,'new distinctive alias',{});self.assertEqual(r['candidates'][0]['route'],'demo.route')
  r=recommendation(e,'new distinctive alias',{});self.assertFalse(any(x['route']=='demo.route' for x in r['candidates']))
if __name__=='__main__':unittest.main()
