"""Non-200 response attribution requires the originally requested URL."""
import unittest
import test_sugra_response_boundary as fixture
from test_sugra_receipts import m
class ResponseStatusTarget(unittest.TestCase):
    result=fixture.ResponseBoundary.result
    def test_changed_target_all_status_classes(self):
        for status,headers in ((429,None),(503,None),(206,None),(200,{"Content-Range":"bytes 0-3/10"})):
            for actual in ("https://example.invalid/fixture",m.BASE+"/other",m.BASE+"/fixture?other=1"):
                with self.subTest(status=status,actual=actual):
                    self.assertEqual(self.result(status,headers,actual),(1,{"error_code":"RESPONSE_TARGET_CHANGED"},0))
    def test_exact_target_semantics_preserved(self):
        for status,code in ((429,"RATE_LIMITED"),(503,"HTTP_ERROR"),(206,"PARTIAL_RESPONSE")):
            with self.subTest(status=status):
                self.assertEqual(self.result(status),(1,{"error_code":code,"http_status":status},0))
        self.assertEqual(self.result(),(0,{"fixture":True},1))
