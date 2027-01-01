import unittest,json
from pathlib import Path
from level_csv import export,read_rows,FIELDS
class Tests(unittest.TestCase):
 def test_sample(self):
  rows=read_rows(export(json.loads(Path(__file__).with_name('example.json').read_text())))
  s={r['id']:r['detail'] for r in rows if r['kind']=='summary'}
  self.assertEqual((s['observed'],s['complete_status'],s['component_count'],s['known_edges']),(3,'unknown',2,1))
  self.assertEqual((rows[-2]['component_kind'],rows[-1]['component_kind'],rows[-1]['lower']),('point','interval','2'))
 def test_maximum(self):
  o=dict(items=[dict(id=f'r{i}',x=str(2*i),y=str((-1)**i)) for i in range(64)],target='0',places=3,mode='half_up')
  r=read_rows(export(o));self.assertEqual((len(r),len(FIELDS)),(213,24))
  self.assertEqual((r[-1]['lower'],r[-1]['kind']),('125','component'))
 def test_literal(self):
  o=dict(items=[dict(id='x',x='0',y='雪,"\r\n'),dict(id='y',x='1',y=None),dict(id='z',x='2')],target='0',places=0,mode='half_even')
  r=read_rows(export(o));self.assertEqual(json.loads(r[23]['y_raw_json']),'雪,"\r\n');self.assertEqual(r[24]['y_raw_json'],'null');self.assertIsNone(r[25]['y_raw_json'])
 def test_refusals(self):
  with self.assertRaises(ValueError):export(dict(items=[dict(id='a',x='0',y='x'*4096)],target='0',places=0,mode='half_even'))
  for bad in ('bad\r\n',','.join(FIELDS)+'\r\nnull\r\n',','.join(FIELDS)+'\r\n'+','.join([' null']*24)+'\r\n'):
   with self.assertRaises(ValueError):read_rows(bad)
if __name__=='__main__':unittest.main()
