import unittest
from sparse_linear_contrast import sparse
def d(rows,weights):return dict(rows=rows,contrasts=[dict(id='C',weights=weights)],places=2,mode='half_even')
class Sparse(unittest.TestCase):
    def test_zero_weight(self):
        r=sparse(d([{'id':'A'},{'id':'B','value':'2'}],{'A':'0','B':'1'}));c=r['contrasts'][0]
        self.assertEqual(c['total'],'2');self.assertEqual(c['contributions'],['0','2']);self.assertEqual(c['contribution_states'],['zero_weight','observed']);self.assertEqual(r['counts']['absent'],1)
    def test_unknown(self):
        c=sparse(d([{'id':'A'},{'id':'B','value':'0'}],{'A':'1','B':'1'}))['contrasts'][0]
        self.assertEqual(c['known_total'],'0');self.assertIsNone(c['total']);self.assertIsNone(c['cancellation_fraction']);self.assertIsNone(c['reconciliation'])
        c=sparse(d([{'id':'A'}],{'A':'1'}))['contrasts'][0];self.assertIsNone(c['known_total']);self.assertIsNone(c['known_reconciliation'])
    def test_states(self):
        rows=[{'id':'A'},{'id':'B','value':None},{'id':'C','value':' '},{'id':'D','value':False},{'id':'E','value':'0'}]
        r=sparse(d(rows,{x['id']:'0' for x in rows}));self.assertEqual(r['counts'],dict(absent=1,null=1,blank=1,invalid=1,observed=1));self.assertEqual(r['contrasts'][0]['total'],'0')
    def test_max(self):
        rows=[{'id':f'R{i}'} for i in range(32)];x=d(rows,{r['id']:'0' for r in rows});x['contrasts']=[dict(id=f'C{i}',weights=x['contrasts'][0]['weights']) for i in range(16)]
        r=sparse(x);self.assertEqual(len(r['contrasts']),16);self.assertTrue(all(c['zero_weight_count']==32 and c['total']=='0' and c['observed_nonzero_weight']==0 for c in r['contrasts']))
    def test_refusals(self):
        for x in [d([{'id':'A','x':1}],{'A':'1'}),d([{'id':'A'}],{}),d([{'id':'A'}],{'A':'invalid'})]:
            with self.assertRaises(ValueError):sparse(x)
