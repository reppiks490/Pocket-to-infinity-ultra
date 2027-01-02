import unittest,json
from pathlib import Path
from reconcile_csv import *
class Tests(unittest.TestCase):
 def test_sparse(self):
    d=json.loads(Path('example.json').read_text());a=decode(encode(d));self.assertEqual(a,records(d));self.assertEqual(a[1][4],'absent');self.assertIsNone(a[1][8]);self.assertEqual(a[5][8],0)
 def test_delta(self):
    d={'kind':'delta','data':{'input':{'budget':{'header_units':0,'row_units':[1000,1000],'row_limit':1,'unit_limit':1000},'observed_parts':[{'part':1,'start':0,'end_exclusive':1,'data_rows':1,'literal_units':999},{'part':2,'start':1,'end_exclusive':2,'data_rows':1,'literal_units':1001}]},'places':0,'mode':'half-even'}}
    a=decode(encode(d));self.assertEqual(a,records(d));self.assertEqual(a[0][9],0);self.assertEqual(a[1][9],-1);self.assertEqual(a[1][11],'0');self.assertIs(a[0][-1],False)
 def test_shape(self):
    for s in ('bad\r\n',','.join(FIELDS)+'\r\nnull\r\n',','.join(FIELDS)+'\r\n'+','.join(['[]']*len(FIELDS))+'\r\n'):
        with self.assertRaises(ValueError):decode(s)
if __name__=='__main__':unittest.main()
