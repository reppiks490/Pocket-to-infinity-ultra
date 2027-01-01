"""A failed error-envelope cleanup is not an accepted status receipt."""
import io,unittest,urllib.error
from unittest.mock import patch
import test_sugra_receipts as f
from test_sugra_receipts import m

class ErrorCleanupFailure(unittest.TestCase):
    fake=f.ConnectorReceipts.fake
    def test_cleanup_failure_refuses_without_status_or_diagnostics(self):
        for exc in (OSError("synthetic secret marker"),RuntimeError("synthetic secret marker"),SystemExit("synthetic secret marker")):
            e=urllib.error.HTTPError(m.BASE+"/fixture",429,"fixture",None,io.BytesIO(b"fixture"))
            with self.subTest(exc=type(exc)),patch.object(e,"close",side_effect=exc) as close:
                self.assertEqual(self.fake(error=e),(1,{"error_code":"INVALID_RESPONSE"}))
                close.assert_called_once_with()
    def test_successful_close_still_binds_rate_limit(self):
        e=urllib.error.HTTPError(m.BASE+"/fixture",429,"fixture",None,io.BytesIO(b"fixture"))
        with patch.object(e,"close",wraps=e.close) as close:
            self.assertEqual(self.fake(error=e),(1,{"error_code":"RATE_LIMITED","http_status":429}))
            close.assert_called_once_with()
