"""Validate the source label and ordinary field keys before URL normalization."""
import unittest
from unittest.mock import patch
import reference_provenance as r
from test_reference_provenance import row
class OrdinaryReference(unittest.TestCase):
    def test_subclass_field_key_refused_before_normalization(self):
        class Key(str):pass
        source=row('r1','https://fixture.invalid/a')
        mutated={Key(k) if k=='url' else k:v for k,v in source.items()}
        with patch.object(r,'normalize_fixture_url',wraps=r.normalize_fixture_url) as normalize:
            with self.assertRaises(ValueError):r.report([mutated],'a'*40)
            normalize.assert_not_called()
    def test_invalid_source_both_positions_refuse_before_row_work(self):
        records=[row('r1','https://fixture.invalid/a')]
        with patch.object(r,'_rows',wraps=r._rows) as read:
            with self.assertRaises(ValueError):r.report(records,'bad')
            for a,b in [('bad','a'*40),('a'*40,'bad')]:
                with self.assertRaises(ValueError):r.compare(records,records,a,b)
            read.assert_not_called()
    def test_ordinary_labels_preserve_equivalence(self):
        a=row('r1','https://fixture.invalid/%7e')
        b=row('r1','https://fixture.invalid/~')
        self.assertEqual(r.compare([a],[b],'a'*40,'b'*40)['delta']['url_spelling_only_changed'],1)
