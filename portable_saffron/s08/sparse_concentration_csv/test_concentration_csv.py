import unittest,json
from pathlib import Path
from concentration_csv import export,read_rows,FIELDS
class Tests(unittest.TestCase):
 def test_sample(self):
  rows=read_rows(export(json.loads(Path(__file__).with_name('example.json').read_text())))
  s={r['id']:r['detail'] for r in rows if r['kind']=='summary'}
  self.assertEqual((s['observed'],s['complete_status'],s['observed_gini'],s['gini_display']),(3,'unknown','1/2','0.50'))
  self.assertEqual(rows[-2]['cumulative_share'],'1/4');self.assertEqual(rows[26]['state'],'absent')
 def test_maximum(self):
  o=dict(items=[dict(id=f'r{i}',value='0' if i<63 else '1') for i in range(64)],places=3,mode='half_up')
  r=read_rows(export(o));self.assertEqual((len(r),len(FIELDS)),(151,13))
  self.assertEqual((r[-1]['cumulative_share'],r[-2]['cumulative_share']),('1','0'))
 def test_literal(self):
  o=dict(items=[dict(id='x',value='雪,"\r\n'),dict(id='y',value=None),dict(id='z')],places=0,mode='half_even')
  r=read_rows(export(o));self.assertEqual(json.loads(r[-3]['raw_json']),'雪,"\r\n');self.assertEqual(r[-2]['raw_json'],'null');self.assertIsNone(r[-1]['raw_json'])
 def test_refusals(self):
  with self.assertRaises(ValueError):export(dict(items=[dict(id='x',value='x'*4096)],places=0,mode='half_even'))
  for bad in ('bad\r\n',','.join(FIELDS)+'\r\nnull\r\n',','.join(FIELDS)+'\r\n'+','.join([' null']*13)+'\r\n'):
   with self.assertRaises(ValueError):read_rows(bad)
if __name__=='__main__':unittest.main()
