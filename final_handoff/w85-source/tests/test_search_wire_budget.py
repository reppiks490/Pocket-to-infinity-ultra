"""JSON escape expansion is not covered by raw SQLite byte accounting."""
import json,unittest
from unittest.mock import patch
import test_search_resource_budget as fixtures
import pocket
class SearchWireBudget(unittest.TestCase):
    setUp=fixtures.SearchResources.setUp
    search=fixtures.SearchResources.search
    def test_wire_exact_boundary_and_one_byte_over(self):
        r=self.search(1)
        encoded=len(json.dumps(r,ensure_ascii=True,allow_nan=False).encode('ascii'))
        with patch.object(pocket,'SEARCH_WIRE_BYTES',encoded,create=True):
            self.assertEqual(self.search(1),r)
        with patch.object(pocket,'SEARCH_WIRE_BYTES',encoded-1,create=True):
            with self.assertRaises(pocket.Refusal) as err:self.search(1)
            self.assertEqual(err.exception.code,'CATALOG_QUERY_FAILED')
    def test_array_separator_and_all_rows_accounted(self):
        r=self.search()
        encoded=len(json.dumps(r,ensure_ascii=True,allow_nan=False).encode('ascii'))
        with patch.object(pocket,'SEARCH_WIRE_BYTES',encoded-1,create=True):
            with self.assertRaises(pocket.Refusal):self.search()
        with patch.object(pocket,'SEARCH_WIRE_BYTES',encoded,create=True):
            self.assertEqual(self.search(),r)
