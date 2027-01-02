import unittest
from literal_grid_units import *
class Tests(unittest.TestCase):
 def test_unicode(self):
    d={'header':['A','B'],'rows':[['e\u0301','🙂'],['é','\r\n'],['','漢']]}
    a=measure(d);self.assertEqual(a['row_units'],[4,3,1]);self.assertEqual(a['total_source_units'],10);self.assertEqual(a['max_cell_units'],2)
 def test_boundary(self):
    self.assertEqual(units('🙂'*2048),4096)
    for v in ('🙂'*2049,'x'*4097,'\x00','\ud800','_x0041_',False,None):
        with self.assertRaises(ValueError):units(v)
 def test_max(self):
    a=measure({'header':['x'],'rows':[['a'*1900] for _ in range(512)]})
    self.assertEqual(a['total_source_units'],972801)
    with self.assertRaises(ValueError):measure({'header':['x'],'rows':[['a'*2000] for _ in range(512)]})
 def test_shape(self):
    for d in ({'header':[],'rows':[['x']]},{'header':['x'],'rows':[[]]},{'header':['x'],'rows':[['']]*513}):
        with self.assertRaises(ValueError):measure(d)
    with self.assertRaises(ValueError):parse('{"header":[],"header":[]}')
 def test_hash_preserves(self):
    a=measure({'header':['h'],'rows':[['é']]})
    b=measure({'header':['h'],'rows':[['e\u0301']]})
    self.assertNotEqual(a['source_sha256'],b['source_sha256'])
if __name__=='__main__':unittest.main()
