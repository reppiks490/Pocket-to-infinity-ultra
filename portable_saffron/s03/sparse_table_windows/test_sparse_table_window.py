import unittest
from sparse_table_window import sparse
def d(a,q):return dict(table=a,windows=q,places=2,mode='half_even')
class Sparse(unittest.TestCase):
    def test_mixed(self):
        r=sparse(d([[{}, {'value':None}, {'value':' '}, {'value':False}, {'value':'0'}, {'value':'2'}]],[[0,0,1,6],[0,0,1,4],[0,4,1,5]]))
        self.assertEqual(r['counts'],dict(absent=1,null=1,blank=1,invalid=1,observed=2))
        a,b,c=r['windows'];self.assertEqual((a['known_total'],a['known_mean'],a['coverage'],a['total']),('2','1','1/3',None))
        self.assertIsNone(b['known_total']);self.assertIsNone(b['known_mean']);self.assertIsNone(b['known_reconciliation'])
        self.assertEqual(c['total'],'0')
    def test_complete(self):
        r=sparse(d([[{'value':'-1/2'},{'value':'1/2'}]],[[0,0,1,2]]))['windows'][0]
        self.assertEqual((r['total'],r['mean'],r['coverage']),('0','0','1'));self.assertTrue(r['complete'])
    def test_overlap(self):
        r=sparse(d([[{'value':'1'},{}],[{'value':'2'},{'value':'3'}]],[[0,0,2,2],[1,0,2,2]]))
        self.assertEqual(r['windows'][0]['known_mean'],'2');self.assertEqual(r['windows'][1]['mean'],'5/2')
    def test_max(self):
        r=sparse(d([[{}]*16 for _ in range(16)],[[0,0,16,16]]*32))
        self.assertEqual(len(r['input_records']),256);self.assertTrue(all(x['known_total'] is None and x['observed_cells']==0 for x in r['windows']))
    def test_refusal(self):
        for x in [d([[{'value':'1','x':2}]],[[0,0,1,1]]),d([[None]],[[0,0,1,1]]),d([[{}]],[[0,0,2,1]])]:
            with self.assertRaises(ValueError):sparse(x)
