import unittest
from sparse_rank_agreement import sparse
def d(rows):return dict(pairs=rows,places=3,mode='half_even')
class Sparse(unittest.TestCase):
    def test_complete_pair_only(self):
        r=sparse(d([{'x':'1','y':'1'},{'x':'0'},{'x':'2','y':'2'}]))
        self.assertEqual((r['complete_pairs'],r['coverage'],r['sign'],r['squared_agreement'],r['full_squared_agreement']),(2,'2/3',1,'1',None))
        self.assertEqual([(x['source_index'],x['rank_x']) for x in r['rows']],[(0,'1'),(2,'2')])
    def test_states(self):
        r=sparse(d([{}, {'x':None,'y':'1'},{'x':' ','y':False},{'x':False,'y':None},{'x':'0','y':'0'}]))
        self.assertEqual(r['x_counts'],dict(absent=1,null=1,blank=1,invalid=1,observed=1));self.assertEqual(r['complete_pairs'],1);self.assertIsNone(r['squared_agreement'])
    def test_empty(self):
        r=sparse(d([{'x':'1'},{'y':'1'}]));self.assertEqual(r['coverage'],'0');self.assertIsNone(r['cross']);self.assertIsNone(r['agreement_display'])
    def test_max_and_full(self):
        r=sparse(d([{'x':str(i),'y':str(63-i)} for i in range(64)]));self.assertEqual((r['full_squared_agreement'],r['full_sign'],r['coverage']),('1',-1,'1'))
    def test_refusals(self):
        for rows in [[],[{'x':'1','unknown':0}],[False],[{}]*65]:
            with self.assertRaises(ValueError):sparse(d(rows))
