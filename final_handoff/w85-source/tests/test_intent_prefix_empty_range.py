"""A missing vocabulary range proves absence without scanning broad prefixes."""
import unittest
from unittest.mock import patch
import intent_prefix as p
def row(i,name):return dict(id=i,name=name,aliases=[],description='',state='declared')
class PrefixEmptyRange(unittest.TestCase):
    def test_broad_then_empty_range_proves_no_match(self):
        rows=[row(i,f'alpha{i}') for i in range(20)]
        with patch.object(p,'MAX_PREFIX_EXPANSIONS',5):
            r=p.prepare_prefix(rows).rank('alp zzz')
            self.assertEqual(r['status'],'NO_MATCH')
            self.assertEqual(r['candidates'],[]);self.assertFalse(r['invocation_authorized'])
    def test_all_nonempty_ranges_keep_expansion_cap(self):
        rows=[row(i,f'alpha{i} zeta') for i in range(20)]
        with patch.object(p,'MAX_PREFIX_EXPANSIONS',5):
            self.assertEqual(p.prepare_prefix(rows).rank('alp zet')['status'],'PREFIX_TOO_BROAD')
    def test_unicode_range_matches_literal_oracle(self):
        vocab=tuple(sorted({'αλφα','αλφά','άλφα','αλφ','αλφabc','éclair','école','é','𐐀text','𐐀tag'}))
        for prefix in ('αλφ','é','éc','𐐀','missing','αλφabc'):
            lo,hi=p._prefix_range(vocab,prefix)
            self.assertEqual(vocab[lo:hi],tuple(x for x in vocab if x.startswith(prefix)))
