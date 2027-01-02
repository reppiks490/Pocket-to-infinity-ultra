import unittest
from sparse_revision import *
def s(rows):return dict(header=['X','Y'],rows=[dict(id=i,cells=c) for i,c in rows])
class Tests(unittest.TestCase):
 def test_states(self):
    a=s([('x',[{'value':''},{}]),('y',[{'value':None},{'value':True}]),('z',[{'value':' '},{'value':'a'}])])
    b=s([('x',[{'value':' '},{'value':''}]),('y',[{'value':'x'},{'value':'y'}]),('z',[{'value':' '},{'value':'b'}])])
    r=compare_sparse(dict(before=a,after=b));self.assertEqual(r['before_states'],dict(absent=1,null=1,invalid=1,observed=3))
    self.assertEqual(r['shared_cell_counts'],dict(comparable=3,changed=2,unchanged=1,unavailable=3));self.assertIsNone(r['full_comparison'])
 def test_full(self):
    a=s([('a',[{'value':''},{'value':'A'}])]);b=s([('a',[{'value':''},{'value':'B'}]),('b',[{'value':''},{'value':''}])])
    r=compare_sparse(dict(before=a,after=b));self.assertEqual(r['added_ids'],['b']);self.assertEqual(r['full_comparison']['counts']['modified'],1)
 def test_zero(self):
    a=s([('a',[{},{}])]);r=compare_sparse(dict(before=a,after=a));self.assertEqual(r['shared_cell_counts']['comparable'],0);self.assertIsNone(r['full_comparison'])
 def test_max(self):
    a=s([(str(i),[{'value':''},{}]) for i in range(256)]);b=s([(str(i),[{'value':''},{'value':''}]) for i in range(256)])
    r=compare_sparse(dict(before=a,after=b));self.assertEqual(r['shared_declared_cells'],512);self.assertEqual(r['shared_cell_counts']['unavailable'],256)
 def test_schema(self):
    for a in (s([('x',[{},{}]),('x',[{},{}])]),s([('x',[{}])]),s([('x',[{'bad':1},{}])])):
        with self.assertRaises(ValueError):compare_sparse(dict(before=a,after=s([])))
if __name__=='__main__':unittest.main()
