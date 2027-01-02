import unittest,json
from pathlib import Path
from threeway_csv import *
class Tests(unittest.TestCase):
 def test_complete(self):
    d=json.loads(Path('example.json').read_text());a=decode(encode(d));self.assertEqual(a,records(d))
    self.assertTrue(any(r[0]=='cell' and r[1]=='f' and r[2]=='conflict' and r[8:11]==['q','L','R'] for r in a))
    self.assertTrue(any(r[0]=='structural_cell' and r[1]=='d' and r[6]=='not_in_roster' and r[9] is None for r in a))
 def test_sparse(self):
    s=lambda v:dict(header=['h'],rows=[dict(id='a',cells=[v])])
    d=dict(kind='sparse',data=dict(ancestor=s({}),left=s({'value':''}),right=s({'value':'x'})))
    a=decode(encode(d));self.assertEqual(a[1][5:11],['absent','observed','observed',None,'','x']);self.assertEqual(a[1][2],'unavailable')
 def test_refusals(self):
    for s in ('bad\r\n',','.join(FIELDS)+'\r\nnull\r\n',','.join(FIELDS)+'\r\n'+','.join(['[]']*len(FIELDS))+'\r\n'):
        with self.assertRaises(ValueError):decode(s)
if __name__=='__main__':unittest.main()
