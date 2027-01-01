import unittest,json
from pathlib import Path
from cdf_csv import export,read_rows,FIELDS
class Tests(unittest.TestCase):
 def test_sample(self):
  rows=read_rows(export(json.loads(Path(__file__).with_name('example.json').read_text())))
  s={r['id']:r['detail'] for r in rows if r['kind']=='summary'}
  self.assertEqual((s['paired'],s['complete_status'],s['observed_cdf_area'],s['rounded_cdf_area']),(3,'unknown','5/2','3'))
  self.assertEqual(rows[-2]['area'],'3/2');self.assertEqual(rows[32]['b_state'],'absent')
 def test_maximum(self):
  o=dict(items=[dict(id=f'r{i}',point=str(i),a='1' if i==0 else '0',b='1' if i==63 else '0') for i in range(64)],places=3,mode='half_up')
  r=read_rows(export(o));self.assertEqual((len(r),len(FIELDS)),(157,22))
  self.assertEqual((r[-1]['cdf_b'],r[-2]['cdf_b']),('1','0'))
 def test_literal(self):
  o=dict(items=[dict(id='x',point='0',a='雪,"\r\n',b=None),dict(id='y',point='1',a='0')],places=0,mode='half_even')
  r=read_rows(export(o));self.assertEqual(json.loads(r[-2]['a_raw_json']),'雪,"\r\n');self.assertEqual(r[-2]['b_raw_json'],'null');self.assertIsNone(r[-1]['b_raw_json'])
 def test_refusals(self):
  with self.assertRaises(ValueError):export(dict(items=[dict(id='a',point='0',a='x'*4096)],places=0,mode='half_even'))
  for bad in ('bad\r\n',','.join(FIELDS)+'\r\nnull\r\n',','.join(FIELDS)+'\r\n'+','.join([' null']*22)+'\r\n'):
   with self.assertRaises(ValueError):read_rows(bad)
if __name__=='__main__':unittest.main()
