import unittest
from offline_catalog import Catalog
class ExactIndex(unittest.TestCase):
 def make(self,count=3):
  c=object.__new__(Catalog);c.groups={'tool':[{'name':'Straße','n':1},{'name':'STRASSE','n':2}],'skill':[{'name':'strasse','n':3}]}
  c.counts={'tool':count,'skill':1};c._search_index=None;c._search_bytes=0;c._exact_index=None
  return c
 def test_casefold_and_stable_kind_tie(self):
  c=self.make()
  for k,expected in [('any',3),('tool',2),('skill',3)]:
   r=c.search({'query':'strasse','kind':k,'operation':'get'})
   self.assertEqual(r['records'][0]['record']['n'],expected)
  self.assertEqual(c.search({'query':'missing','kind':'any','operation':'get'})['count'],0)
  self.assertEqual(c._search_bytes,0)
 def test_large_registry_fallback(self):
  c=self.make(12000)
  self.assertEqual(c.search({'query':'strasse','kind':'any','operation':'get'})['records'][0]['record']['n'],3)
  self.assertIs(c._exact_index,False)
 def test_search_semantics_and_no_query_cache(self):
  c=self.make()
  r=c.search({'query':'stra','kind':'any','operation':'search','limit':3})
  self.assertEqual(r['count'],3)
  self.assertIsNone(c._exact_index)
  c.search({'query':'strasse','kind':'any','operation':'get'})
  self.assertEqual(list(c._exact_index),['strasse'])
