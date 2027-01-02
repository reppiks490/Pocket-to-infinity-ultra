import unittest
from sparse_threeway import *
def s(rows):return dict(header=['x','y'],rows=[dict(id=i,cells=v) for i,v in rows])
def v(x):return {'value':x}
class Tests(unittest.TestCase):
 def test_known_lower_bound(self):
    a=s([('a',[v('a'),{}]),('d',[v('x'),{}])])
    l=s([('a',[v('L'),{}]),('n',[v('x'),{}])])
    r=s([('a',[v('R'),v('')]),('d',[v('Y'),{}]),('n',[v('z'),{}])])
    q=compare_sparse(dict(ancestor=a,left=l,right=r))
    self.assertEqual(q['known_conflict_rows'],3);self.assertEqual(q['partial_rows'],3);self.assertEqual(q['common_cell_counts']['unavailable'],1);self.assertIsNone(q['full_review'])
 def test_unknown_not_equal(self):
    a=s([('a',[v(''),{}])]);l=s([]);r=s([('a',[v(''),v('')])])
    q=compare_sparse(dict(ancestor=a,left=l,right=r))
    self.assertEqual(q['details'][0]['state'],'delete_edit_unavailable');self.assertEqual(q['known_conflict_rows'],0);self.assertIsNone(q['full_review'])
 def test_empty_literal_observed(self):
    a=s([('a',[v(''),v(' ')])]);l=s([('a',[v('x'),v(' ')])]);r=s([('a',[v(''),v('y')])])
    q=compare_sparse(dict(ancestor=a,left=l,right=r));self.assertEqual(q['common_comparable_cells'],2);self.assertEqual(q['full_review']['row_counts']['compatible_distinct'],1)
 def test_schema(self):
    a=s([]);b=s([('a',[{},{}])]);b['header']=['y','x']
    with self.assertRaises(ValueError):compare_sparse(dict(ancestor=a,left=b,right=a))
if __name__=='__main__':unittest.main()
