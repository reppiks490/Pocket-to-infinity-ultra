import unittest
from sparse_recurrence import sparse
def c(a,s,n,b='0'):return dict(coefficients=a,seeds=s,terms=n,bias=b,places=2,mode='half_even')
class Sparse(unittest.TestCase):
    def test_cancel(self):
        r=sparse(c(['1','-1'],[{}, {'value':'0'}],5))
        self.assertEqual(r['values'],[None,'0',None,None,'0'])
        self.assertEqual(r['forms'][-1]['unknown_weights'],['0','0'])
        self.assertIsNone(r['rows'][-1]['reconciliation'])
        self.assertEqual(r['rows'][-1]['value_display']['display'],'0.00')
    def test_states(self):
        r=sparse(c(['0']*5,[{}, {'value':None},{'value':' '},{'value':False},{'value':'0'}],6))
        self.assertEqual(r['counts'],dict(absent=1,null=1,blank=1,invalid=1,observed=1))
        self.assertEqual(r['values'],[None,None,None,None,'0','0'])
        self.assertEqual(r['exact_terms'],2)
    def test_full(self):
        r=sparse(c(['1/2'],[{'value':'2'}],5,'-1/3'))
        self.assertEqual(r['values'],['2','2/3','0','-1/3','-1/2'])
        self.assertIsNotNone(r['rows'][-1]['reconciliation'])
    def test_max(self):
        r=sparse(c(['1']+['0']*7,[{}]*8,32))
        self.assertEqual(len(r['forms']),32);self.assertEqual(r['exact_terms'],0)
        self.assertEqual(r['forms'][-1]['unknown_weights'],['0']*7+['1'])
    def test_refusals(self):
        for d in [c(['1'],[{'value':'1','x':2}],2),c(['1'],[False],2),c(['1'],[{}],33)]:
            with self.assertRaises(ValueError):sparse(d)
