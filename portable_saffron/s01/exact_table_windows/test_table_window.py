import unittest
from table_window import evaluate,load
class Table(unittest.TestCase):
    def test_overlap(self):
        d=dict(table=[['1','2'],['3','4']],windows=[[0,0,2,2],[0,0,1,2],[0,1,2,2]])
        r=evaluate(d);self.assertEqual([(x['total'],x['mean']) for x in r['windows']],[('10','5/2'),('3','3/2'),('6','3')])
    def test_cancellation(self):
        r=evaluate(dict(table=[['999999999999','1/999999999999','-999999999999']],windows=[[0,0,1,3]]))
        self.assertEqual(r['windows'][0]['total'],'1/999999999999');self.assertNotEqual(r['windows'][0]['total'],'0')
    def test_fraction(self):
        r=evaluate(dict(table=[['-1/3','1/2'],['1/4','-1/6']],windows=[[0,0,2,2],[1,1,2,2]]))
        self.assertEqual(r['windows'][0]['total'],'1/4');self.assertEqual(r['windows'][1]['mean'],'-1/6')
    def test_max(self):
        r=evaluate(dict(table=[['1']*16 for _ in range(16)],windows=[[0,0,16,16]]*32))
        self.assertEqual(len(r['windows']),32);self.assertTrue(all(x['total']=='256' and x['mean']=='1' for x in r['windows']))
    def test_refusals(self):
        cases=[dict(table=[],windows=[[0,0,1,1]]),dict(table=[['1'],['1','2']],windows=[[0,0,1,1]]),dict(table=[['1']],windows=[[0,0,0,1]]),dict(table=[['1']],windows=[[0,0,2,1]]),dict(table=[['1']],windows=[[False,0,1,1]]),dict(table=[['1/0']],windows=[[0,0,1,1]]),dict(table=[['1']],windows=[[0,0,1,1]]*33)]
        for d in cases:
            with self.assertRaises(ValueError):evaluate(d)
        with self.assertRaises(ValueError):load('{"x":1,"x":2}')
