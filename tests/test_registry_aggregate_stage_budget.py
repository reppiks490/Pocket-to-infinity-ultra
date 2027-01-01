"""Aggregate stage budget is distinct from each stage's row budget."""
import unittest
from unittest.mock import patch
import registry_route_metadata as m
class AggregateStageBudget(unittest.TestCase):
    def test_aggregate_limit_on_each_comparison(self):
        for method,payload in ((m.compare_metadata,{1:(b"a"*32,)*4,2:(b"b"*32,)*4}),
                               (m.compare_reference_metadata,{1:(b"a"*32,)*2,2:(b"b"*32,)*2}),
                               (m.compare_reference_membership,{1,2})):
            with self.subTest(method=method.__name__),patch.object(m,"MAX_HISTORY_ROWS",3,create=True):
                with self.assertRaises(m.structure.AuditRefusal):
                    method([("OBSERVED",payload),("OBSERVED",payload)])
    def test_exact_limit_and_unknown_stage(self):
        with patch.object(m,"MAX_HISTORY_ROWS",4,create=True):
            p={1,2}
            r=m.compare_reference_membership([("OBSERVED",p),("READ_REFUSED",None),("OBSERVED",p)])
            self.assertEqual(r["status"],"UNVERIFIED")
            self.assertEqual(r["unverified_stages"],1)
            self.assertFalse(r["execution_authorized"])
