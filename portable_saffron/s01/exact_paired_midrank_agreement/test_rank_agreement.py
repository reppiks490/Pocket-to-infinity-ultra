import unittest
from rank_agreement import evaluate,load
class Agreement(unittest.TestCase):
    def test_perfect(self):
        for y,sign in [(['1','2','3'],1),(['3','2','1'],-1)]:
            r=evaluate({'pairs':list(map(list,zip(['1','2','3'],y)))})
            self.assertEqual((r['sign'],r['squared_agreement']),(sign,'1'))
    def test_ties(self):
        r=evaluate({'pairs':[['1','1'],['1','2'],['2','3']]})
        self.assertEqual([x['rank_x'] for x in r['rows']],['3/2','3/2','3']);self.assertEqual(r['squared_agreement'],'3/4')
    def test_zero_and_constant(self):
        r=evaluate({'pairs':[['1','2'],['2','4'],['3','1'],['4','3']]});self.assertEqual((r['sign'],r['squared_agreement']),(0,'0'))
        self.assertEqual(evaluate({'pairs':[['1','1'],['1','2']]})['status'],'constant_rank')
        self.assertEqual(evaluate({'pairs':[['0','0']]})['status'],'insufficient_pairs')
    def test_exact_order(self):
        r=evaluate({'pairs':[['999999999999','2'],['999999999998.999999999999','1']]})
        self.assertEqual(r['squared_agreement'],'1');self.assertEqual(r['sign'],1)
    def test_max(self):
        r=evaluate({'pairs':[[str(i),str(i//2)] for i in range(64)]});self.assertEqual(r['pairs'],64);self.assertEqual(r['sign'],1)
    def test_refusals(self):
        for p in ([],[['1','2']]*65,[['1']],[[False,'1']],[['1/0','2']],[['nan','2']]):
            with self.assertRaises(ValueError):evaluate({'pairs':p})
        with self.assertRaises(ValueError):load('{"pairs":[],"pairs":[]}')
