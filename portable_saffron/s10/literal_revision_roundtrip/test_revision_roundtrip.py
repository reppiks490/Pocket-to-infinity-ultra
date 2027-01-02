import unittest,copy,json
from pathlib import Path
from revision_roundtrip import roundtrip,_replay,compare
class Tests(unittest.TestCase):
 def test_sample(self):
    d=json.loads(Path('example.json').read_text());old=copy.deepcopy(d);r=roundtrip(d)
    self.assertTrue(r['exact_forward']);self.assertTrue(r['exact_reverse']);self.assertEqual(d,old)
 def test_mutations(self):
    d=json.loads(Path('example.json').read_text());a=d['before'];r=compare(d)
    for kind in ('source','target','order','before','after','metadata'):
      c=copy.deepcopy(r)
      if kind=='source':c['before_sha256']='0'*64
      elif kind=='target':c['after_sha256']='0'*64
      elif kind=='order':c['after_order'].reverse()
      elif kind=='before':next(x for x in c['details'] if x['changes'])['changes'][0]['before']='wrong'
      elif kind=='after':next(x for x in c['details'] if x['changes'])['changes'][0]['after']='wrong'
      else:c['counts']['modified']+=1
      with self.assertRaises(ValueError):_replay(a,c)
 def test_max(self):
    a=dict(header=['V'],rows=[dict(id=f'r{i}',cells=['e\u0301']) for i in range(256)])
    b=dict(header=['V'],rows=[dict(id=f'r{i}',cells=['é\r\n🙂']) for i in reversed(range(256))])
    self.assertEqual(roundtrip(dict(before=a,after=b))['shared_changed_cells'],256)
 def test_empty(self):
    a=dict(header=['V'],rows=[]);b=dict(header=['V'],rows=[dict(id='x',cells=[''])])
    self.assertTrue(roundtrip(dict(before=a,after=b))['exact_reverse'])
if __name__=='__main__':unittest.main()
