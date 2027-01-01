"""Casefolded broker headers cannot be silently shadowed between stores."""
import unittest
import test_sugra_header_budget as fixtures
class DuplicateBrokerHeaders(unittest.TestCase):
    run_broker=fixtures.HeaderBudget.run_broker
    def test_cross_store_duplicate_refused_even_same_value(self):
        for pair in (('fixture','fixture'),('one','two')):
            def broker(req,*a,**kw):
                req.add_header('X-Fixture-Label',pair[0])
                req.add_unredirected_header('x-fixture-label',pair[1])
            with self.subTest(pair=pair):self.run_broker(broker)
    def test_raw_case_variant_duplicate_refused(self):
        def broker(req,*a,**kw):
            req.headers['X-Fixture-Label']='one'
            req.headers['x-fixture-label']='two'
        self.run_broker(broker)
    def test_distinct_single_labels_preserved(self):
        def broker(req,*a,**kw):
            req.add_header('X-Fixture-Label','one')
            req.add_unredirected_header('X-Fixture-Other','two')
        self.run_broker(broker,True)
