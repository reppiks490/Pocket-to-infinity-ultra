import unittest
from linear_contrast import evaluate,load
def d(v,w):return dict(rows=[{'id':f'R{i}','value':a} for i,a in enumerate(v)],contrasts=[{'id':'C','weights':{f'R{i}':a for i,a in enumerate(w)}}])
class Contrast(unittest.TestCase):
    def test_signed(self):
        c=evaluate(d(['3','5'],['1','-1']))['contrasts'][0];self.assertEqual((c['total'],c['positive'],c['negative'],c['absolute'],c['cancellation_fraction']),('-2','3','-5','8','3/4'))
        self.assertTrue(c['offset_invariant'])
    def test_offset(self):
        a=evaluate(d(['1/2','3'],['2','-2']))['contrasts'][0];b=evaluate(d(['21/2','13'],['2','-2']))['contrasts'][0];self.assertEqual(a['total'],b['total']);self.assertNotEqual(a['absolute'],b['absolute'])
    def test_cancel(self):
        c=evaluate(d(['999999999999','1/999999999999','999999999999'],['1','1','-1']))['contrasts'][0];self.assertEqual(c['total'],'1/999999999999');self.assertFalse(c['offset_invariant'])
    def test_zero(self):
        c=evaluate(d(['1'],['0']))['contrasts'][0];self.assertEqual(c['total'],'0');self.assertIsNone(c['cancellation_fraction'])
    def test_max(self):
        x=d(['1']*32,['1']*32);x['contrasts']=[{'id':f'C{i}','weights':x['contrasts'][0]['weights']} for i in range(16)];r=evaluate(x);self.assertEqual(len(r['contrasts']),16);self.assertEqual(r['contrasts'][-1]['total'],'32')
    def test_refusals(self):
        a=d(['1'],['1'])
        cases=[d([],[]),d(['1'],[]),d(['1'],['nan']),d(['1']*33,['1']*33),dict(rows=a['rows']*2,contrasts=a['contrasts']),dict(rows=a['rows'],contrasts=a['contrasts']*2)]
        for c in cases:
            with self.assertRaises(ValueError):evaluate(c)
        with self.assertRaises(ValueError):load('{"x":1,"x":2}')
