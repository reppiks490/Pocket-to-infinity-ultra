import unittest
from unittest.mock import patch
import pocket
class RecoveredKindFilter(unittest.TestCase):
    def test_malformed_kind_refused_before_inventory(self):
        for kind in ('','  ','a\0b',False,[],b'local','é'*3000,'\ud800'):
            with patch.object(pocket.core,'manifest') as manifest:
                with self.assertRaises(pocket.Refusal):pocket.local_rows('x',kind)
                manifest.assert_not_called()
    def test_valid_unknown_filter_is_empty(self):
        with patch.object(pocket.core,'manifest') as manifest:
            self.assertEqual(pocket.local_rows('x','valid_unknown'),[])
            manifest.assert_not_called()
