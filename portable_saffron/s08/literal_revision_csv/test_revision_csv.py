import unittest,json
from pathlib import Path
from revision_csv import *
class Tests(unittest.TestCase):
 def test_complete(self):
    d=json.loads(Path('example.json').read_text());r=decode(encode(d));self.assertEqual(r,records(d))
    self.assertIn(['cell','b','changed',None,None,None,1,'Text','observed','observed','é','e\u0301'],r)
    self.assertTrue(any(x[-2] is None and x[-1]=='🙂' for x in r))
 def test_sparse(self):
    d=dict(kind='sparse',data=dict(before=dict(header=['h'],rows=[dict(id='a',cells=[{}])]),after=dict(header=['h'],rows=[dict(id='a',cells=[{'value':''}])])))
    a=decode(encode(d));self.assertEqual(a[0][-4:],['absent','observed',None,''])
 def test_shape(self):
    for s in ('bad\r\n',','.join(FIELDS)+'\r\nnull\r\n',','.join(FIELDS)+'\r\n'+','.join(['[]']*len(FIELDS))+'\r\n'):
        with self.assertRaises(ValueError):decode(s)
if __name__=='__main__':unittest.main()
