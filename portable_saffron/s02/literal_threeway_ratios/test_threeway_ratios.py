import unittest,json
from pathlib import Path
from threeway_ratios import report
class Tests(unittest.TestCase):
 def test_denoms(self):
    a=report(json.loads(Path('example.json').read_text()))['ratios']
    self.assertEqual(a['conflict_rows_over_union']['exact_fraction'],'3/5')
    self.assertEqual(a['common_rows_over_union']['exact_fraction'],'3/5')
    self.assertEqual(a['conflicting_common_cells']['exact_fraction'],'1/6')
    self.assertEqual(a['conflict_among_changed_common_cells']['exact_fraction'],'1/3')
 def test_zero(self):
    s={'header':['h'],'rows':[]};a=report(dict(review=dict(ancestor=s,left=s,right=s),places=0,mode='half-even'))
    self.assertTrue(all(x['display'] is None for x in a['ratios'].values()))
 def test_refuse(self):
    for p,m in [(-1,'half-up'),(0,'nearest'),(True,'half-even')]:
      with self.assertRaises(ValueError):report(dict(review={},places=p,mode=m))
if __name__=='__main__':unittest.main()
