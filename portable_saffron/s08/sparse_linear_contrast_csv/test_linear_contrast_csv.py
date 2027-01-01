import unittest,json,csv,io
from pathlib import Path
from linear_contrast_csv import export,read_rows,FIELDS
class Tests(unittest.TestCase):
 def test_sample(self):
    s=export(json.loads(Path('example.json').read_text())); r=read_rows(s)
    self.assertEqual(len(r),23)
    c={x['id']:x for x in r if x['kind']=='contrast'}
    self.assertEqual((c['Known']['total'],c['Unknown']['known_total'],c['Unknown']['total'],c['Zero']['total']),('-2','0',None,'0'))
    t={(x['contrast_id'],x['row_id']):x for x in r if x['kind']=='term'}
    self.assertEqual((t['Known','A']['contribution_state'],t['Unknown','A']['contribution'],t['Known','B']['contribution_state']),('zero_weight',None,'observed'))
    self.assertEqual(s.count('\r\n'),24)
 def test_maximum(self):
    ids=['r'+str(i) for i in range(32)]
    d=dict(rows=[dict(id=i) for i in ids],contrasts=[dict(id='c'+str(i),weights=dict.fromkeys(ids,'0')) for i in range(16)],places=2,mode='half_even')
    r=read_rows(export(d))
    self.assertEqual(len(r),568)
    self.assertEqual(sum(x['kind']=='term' and x['contribution']=='0' and x['contribution_state']=='zero_weight' for x in r),512)
    self.assertTrue(all(x['total']=='0' and x['observed_nonzero_weight']==0 for x in r if x['kind']=='contrast'))
 def test_raw_and_errors(self):
    d=json.loads(Path('example.json').read_text());d['rows'][0]['value']='=1,"é"\r\n😀'
    s=export(d);r=read_rows(s)
    self.assertEqual(next(x['raw'] for x in r if x['kind']=='row' and x['id']=='A'),d['rows'][0]['value'])
    self.assertTrue(s.isascii())
    d['rows'][0]['value']='x'*4096
    with self.assertRaises(ValueError):export(d)
    for bad in ('wrong\r\n',s+'null\r\n',s.replace('"null"', 'null',1).replace('null','NaN',1)):
      with self.assertRaises(ValueError):read_rows(bad)
