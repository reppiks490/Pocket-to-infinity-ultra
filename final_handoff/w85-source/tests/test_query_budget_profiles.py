"""Combined-only query profiles must never reset each other's VM budgets."""
import unittest
from unittest.mock import patch
import pocket
import test_search_resource_budget as fixtures
class QueryProfiles(unittest.TestCase):
    setUp=fixtures.SearchResources.setUp
    def test_overlapping_profiles_refuse(self):
        import sqlite3
        with patch.object(pocket,'DB',self.db):
            with self.assertRaises(sqlite3.DatabaseError):
                pocket.rows('SELECT idx FROM records',required_tables=('records','invoke_registry'),route_alias_guard=True,search_budget=True)
