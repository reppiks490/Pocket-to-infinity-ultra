import unittest
from literal_revision import *
def snap(rows):return {'header':['Name','Text'],'rows':[{'id':i,'cells':c} for i,c in rows]}
class Tests(unittest.TestCase):
 def test_revision(self):
    a=snap([('a',['A','']),('b',['B','é']),('c',['C','x'])]);b=snap([('b',['B','e\u0301']),('a',['A','']),('d',['D','🙂'])]);r=compare(dict(before=a,after=b))
    self.assertEqual(r['counts'],dict(added=1,removed=1,unchanged=1,modified=1));self.assertEqual(r['shared_changed_cells'],1);self.assertEqual(r['shared_rank_changed_rows'],2);self.assertNotEqual(r['before_sha256'],r['after_sha256'])
 def test_insertion_not_reorder(self):
    a=snap([('a',['A','']),('b',['B',''])]);b=snap([('z',['Z',''])]+[(r['id'],r['cells']) for r in a['rows']]);r=compare(dict(before=a,after=b));self.assertEqual(r['shared_rank_changed_rows'],0)
 def test_empty(self):
    a=snap([]);b=snap([('a',['',''])]);r=compare(dict(before=a,after=b));self.assertEqual(r['counts']['added'],1);self.assertEqual(r['details'][0]['after_cells'],['',''])
 def test_max(self):
    a=snap([(f'r{i}',['x','']) for i in range(256)]);b=snap([(f'r{i}',['x','y']) for i in reversed(range(256))]);r=compare(dict(before=a,after=b));self.assertEqual(r['shared_changed_cells'],256);self.assertEqual(r['shared_rank_changed_rows'],256)
 def test_refuse(self):
    a=snap([])
    for b in (snap([('x',['a','b']),('x',['c','d'])]),snap([('x',['a'])]),snap([('x',['a',None])]),snap([('x y',['a','b'])]),{'header':['other'],'rows':[]},snap([(f'r{i}',['a','b']) for i in range(257)])):
        with self.assertRaises(ValueError):compare(dict(before=a,after=b))
if __name__=='__main__':unittest.main()
