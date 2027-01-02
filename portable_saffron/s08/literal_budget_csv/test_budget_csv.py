import unittest
from budget_csv import *
class Tests(unittest.TestCase):
 def test_full(self):
    d={'kind':'full','data':{'budget':{'header_units':1,'row_units':[9,0,9],'row_limit':2,'unit_limit':10},'places':1,'mode':'half-even'}}
    a=decode(encode(d));self.assertEqual(a,records(d));self.assertEqual(a[1][12],0);self.assertEqual(a[2][3:5],[2,3])
 def test_sparse(self):
    d={'kind':'sparse','data':{'header_units':1,'row_limit':2,'unit_limit':10,'rows':[{},{"units":0},{"units":None},{"units":10},{"units":4}]}}
    a=decode(encode(d));self.assertEqual(a,records(d));self.assertEqual(a[1][6:8],['absent',None]);self.assertEqual(a[2][6:8],['observed',0]);self.assertIs(a[4][16],True)
 def test_shape(self):
    for s in ('bad\r\n',','.join(FIELDS)+'\r\nnull\r\n',','.join(FIELDS)+'\r\n'+','.join(['[]']*len(FIELDS))+'\r\n'):
        with self.assertRaises(ValueError):decode(s)
if __name__=='__main__':unittest.main()
