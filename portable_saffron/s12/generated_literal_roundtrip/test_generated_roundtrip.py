import unittest
from generated_roundtrip import roundtrip
class Tests(unittest.TestCase):
 def test_unicode(self):
    d={'header':['A','B'],'rows':[['e\u0301','🙂'],['é','\r\n'],['','漢'],['=literal','1.00']]}
    a=roundtrip(d);self.assertEqual(a,roundtrip(d));self.assertEqual(a['value_positions'],10);self.assertTrue(a['exact_reconstruction'])
 def test_512(self):
    a=roundtrip({'header':['h'],'rows':[['a'*1900] for _ in range(512)]})
    self.assertEqual(a['parts'],[127,127,127,127,4]);self.assertEqual(a['value_positions'],517)
 def test_limit(self):
    a=roundtrip({'header':['h'],'rows':[['a'*4096] for _ in range(61)]+[['a'*143],['a']]})
    self.assertEqual(a['part_units'],[250000,2])
 def test_invalid(self):
    for g in ({'header':['h'],'rows':[['\x00']]},{'header':['h'],'rows':[['🙂'*2049]]},{'header':['h'*4096]*32,'rows':[['a'*4096]*32]}):
        with self.assertRaises(ValueError):roundtrip(g)
if __name__=='__main__':unittest.main()
