import unittest,json,csv,io
from pathlib import Path
from projection_csv import export,read_rows,FIELDS
class Tests(unittest.TestCase):
 def test_sample(self):
  rows=read_rows(export(json.loads(Path(__file__).with_name('example.json').read_text())))
  s={r['id']:r['detail'] for r in rows if r['kind']=='summary'}
  self.assertEqual((s['paired'],s['complete_status'],s['observed_coefficient'],s['rounded_residual_dot_exact_axis']),(2,'unknown','1/5','1'))
  a,b,c,d,e=rows[-5:]
  self.assertEqual((a['projection'],b['residual'],c['axis_raw_json'],d['vector_raw_json'],e['axis_raw_json']),('1/5','-2/5',None,'null','true'))
 def test_maximum(self):
  o=dict(items=[dict(id=f'r{i}',vector=str(i),axis=str(i)) for i in range(32)],places=3,mode='half_up')
  text=export(o); r=read_rows(text)
  self.assertEqual((len(r),len(FIELDS)),(64,18))
  self.assertEqual([x['residual'] for x in r[-32:]],['0']*32)
  self.assertEqual(r[-32]['vector'],'0')
  self.assertTrue(text.endswith('\r\n'))
 def test_literal(self):
  o=dict(items=[dict(id='x',vector='雪,"\r\n',axis='0'),dict(id='y',vector='',axis=None)],places=0,mode='half_even')
  r=read_rows(export(o));self.assertEqual(json.loads(r[-2]['vector_raw_json']),'雪,"\r\n');self.assertEqual(r[-1]['vector_state'],'blank')
  self.assertEqual(r[-1]['axis_raw_json'],'null')
 def test_refusals(self):
  o=dict(items=[dict(id='x',vector='x'*4096)],places=0,mode='half_even')
  with self.assertRaises(ValueError):export(o)
  for bad in ('bad\r\n',','.join(FIELDS)+'\r\nnull\r\n',','.join(FIELDS)+'\r\n'+','.join([' null']*18)+'\r\n'):
   with self.assertRaises(ValueError):read_rows(bad)
if __name__=='__main__':unittest.main()
