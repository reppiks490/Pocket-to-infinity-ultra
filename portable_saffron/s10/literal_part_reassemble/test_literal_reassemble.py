import unittest,copy
from literal_reassemble import *
from row_budget import plan
def envelope(g):
    m=measure(g);p=plan(dict(header_units=m['header_units'],row_units=m['row_units'],row_limit=127,unit_limit=250000))
    return dict(header=g['header'],data_rows=len(g['rows']),source_sha256=m['source_sha256'],parts=[dict(part=x['part'],start=x['start'],end_exclusive=x['end_exclusive'],header=g['header'][:],rows=copy.deepcopy(g['rows'][x['start']:x['end_exclusive']])) for x in p['parts']])
class Tests(unittest.TestCase):
 def test_unicode(self):
    g={'header':['A','B'],'rows':[['e\u0301','🙂'],['é','\r\n'],['','漢']]}
    self.assertEqual(reassemble(envelope(g))['grid'],g)
 def test_same_units_mutation(self):
    g={'header':['H'],'rows':[['a'],['b']]};d=envelope(g);d['parts'][0]['rows'][0][0]='z'
    with self.assertRaisesRegex(ValueError,'digest'):reassemble(d)
 def test_max(self):
    g={'header':['H'],'rows':[['x'*1900] for _ in range(512)]};a=reassemble(envelope(g));self.assertEqual(a['grid'],g);self.assertEqual(a['part_count'],5)
 def test_missing_duplicate_and_header(self):
    g={'header':['H'],'rows':[['x']]*128}
    for kind in ('missing','duplicate','header','gap','count'):
      d=envelope(g)
      if kind=='missing':d['parts'].pop()
      elif kind=='duplicate':d['parts'].append(d['parts'][0])
      elif kind=='header':d['parts'][1]['header']=['h']
      elif kind=='gap':d['parts'][1]['start']+=1
      else:d['data_rows']=129
      with self.assertRaises(ValueError):reassemble(d)
 def test_noncanonical(self):
    g={'header':['H'],'rows':[['a'],['b']]};d=envelope(g)
    d['parts']=[dict(part=i+1,start=i,end_exclusive=i+1,header=['H'],rows=[r]) for i,r in enumerate(g['rows'])]
    with self.assertRaisesRegex(ValueError,'noncanonical'):reassemble(d)
if __name__=='__main__':unittest.main()
