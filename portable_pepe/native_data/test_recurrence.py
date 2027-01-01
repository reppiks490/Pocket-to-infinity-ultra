import unittest
from recurrence import evaluate,load
def case(c,seed,n,b='0'):
    return dict(coefficients=c,seeds=seed,bias=b,terms=n)
class Recurrence(unittest.TestCase):
    def test_fibonacci(self):
        r=evaluate(case(['1','1'],['0','1'],8))
        self.assertEqual(r['values'],['0','1','1','2','3','5','8','13'])
        self.assertEqual(r['rows'][-1]['contributions'],['8','5'])
    def test_fraction_bias(self):
        r=evaluate(case(['1/2'],['2'],5,'-1/3'))
        self.assertEqual(r['values'],['2','2/3','0','-1/3','-1/2'])
    def test_cancel(self):
        r=evaluate(case(['1','-1'],['999999999999','999999999999'],3,'1/999999999999'))
        self.assertEqual(r['values'][-1],'1/999999999999')
        self.assertNotEqual(r['values'][-1],'0')
    def test_seed_only(self):
        self.assertEqual(evaluate(case(['-1','2'],['1','3'],2))['values'],['1','3'])
    def test_maximum(self):
        r=evaluate(case(['1']+['0']*7,['1']*8,32))
        self.assertEqual(r['values'],['1']*32);self.assertEqual(len(r['rows']),24)
    def test_refusals(self):
        bad=[case([],[],1),case(['1'],['0','1'],2),case(['1','2'],['0','1'],1),case(['1'],['1'],33),case(['1'],['1'],True),case(['nan'],['0'],2),case(['1/0'],['0'],2)]
        for d in bad:
            with self.subTest(d=d):
                with self.assertRaises(ValueError):evaluate(d)
        with self.assertRaises(ValueError):load('{"x":1,"x":2}')
