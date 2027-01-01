"""A status from a different URL is not a receipt for the requested route."""
import io,unittest,urllib.error
from unittest.mock import patch
import test_sugra_receipts as fixture
from test_sugra_receipts import m
class ErrorTarget(unittest.TestCase):
    fake=fixture.ConnectorReceipts.fake
    def error(self,url,code=429):
        return urllib.error.HTTPError(url,code,"fixture",None,io.BytesIO(b"synthetic marker"))
    def test_changed_host_path_and_query_never_attribute_rate_limit(self):
        for actual in ("https://example.invalid/fixture",m.BASE+"/other",m.BASE+"/fixture?other=1"):
            with self.subTest(actual=actual):
                self.assertEqual(self.fake(error=self.error(actual)),(1,{"error_code":"RESPONSE_TARGET_CHANGED"}))
    def test_malformed_url_accessor_is_redacted(self):
        err=self.error(m.BASE+"/fixture")
        with patch.object(err,"geturl",side_effect=RuntimeError("synthetic private marker")):
            self.assertEqual(self.fake(error=err),(1,{"error_code":"INVALID_RESPONSE"}))
    def test_exact_target_status_and_cleanup_remain_valid(self):
        err=self.error(m.BASE+"/fixture")
        self.assertEqual(self.fake(error=err),(1,{"http_status":429,"error_code":"RATE_LIMITED"}))
        err=self.error(m.BASE+"/fixture",503)
        self.assertEqual(self.fake(error=err),(1,{"http_status":503,"error_code":"HTTP_ERROR"}))
