import unittest
from threeway_review import *
def snap(rows):return dict(header=['X','Y'],rows=[dict(id=i,cells=v) for i,v in rows])
def fixture():
 a=snap([('a',['a','b']),('d',['x','y']),('e',['z','z']),('f',['q','q'])])
 l=snap([('a',['A','b']),('e',['z','z']),('f',['L','q']),('n',['n','x'])])
 r=snap([('a',['a','B']),('d',['x','Y']),('e',['z','z']),('f',['R','q']),('n',['n','y'])])
 return dict(ancestor=a,left=l,right=r)
class Tests(unittest.TestCase):
 def test_conflicts(self):
    r=review(fixture());states={x['id']:x['state'] for x in r['details']}
    self.assertEqual(states,dict(a='compatible_distinct',d='delete_edit_conflict',e='unchanged',f='cell_conflict',n='addition_conflict'))
    self.assertEqual(r['conflict_rows'],3);self.assertEqual(r['cell_counts']['conflict'],1);self.assertNotIn('merged',r)
 def test_add_delete_same(self):
    a=snap([('x',['',''])]);b=snap([('y',['a','b'])]);r=review(dict(ancestor=a,left=b,right=b))
    self.assertEqual(r['row_counts']['same_addition'],1);self.assertEqual(r['row_counts']['both_removed'],1)
 def test_order(self):
    a=snap([(i,['','']) for i in 'abc']);l=snap([(i,['','']) for i in 'bac']);r=snap([(i,['','']) for i in 'acb']);v=review(dict(ancestor=a,left=l,right=r))
    self.assertEqual(v['common_order_state'],'conflict');self.assertEqual(v['conflict_rows'],0)
 def test_literal_empty(self):
    a=snap([('a',['','é'])]);l=snap([('a',[' ','é'])]);r=snap([('a',['','e\u0301'])])
    self.assertEqual(review(dict(ancestor=a,left=l,right=r))['row_counts']['compatible_distinct'],1)
 def test_refusal(self):
    d=fixture();d['right']['header']=['Y','X']
    with self.assertRaises(ValueError):review(d)
if __name__=='__main__':unittest.main()
