"""An HTTP error status must stay bound across cleanup and error shape."""
import io,unittest,urllib.error
from unittest.mock import patch
import test_sugra_receipts as f
from test_sugra_receipts import m
class ErrorCleanupBinding(unittest.TestCase):
    fake=f.ConnectorReceipts.fake
    def err(self,code=429):return urllib.error.HTTPError(m.BASE+'/fixture',code,'fixture',None,io.BytesIO(b'synthetic'))
    def test_status_or_target_mutation_during_close_refuses(self):
        for field in ('status','target'):
            e=self.err();close=e.close
            def change():
                if field=='status':e.code=503
                else:e.url=m.BASE+'/other'
                close()
            with self.subTest(field=field),patch.object(e,'close',side_effect=change):
                self.assertEqual(self.fake(error=e),(1,{'error_code':'INVALID_RESPONSE'}))
    def test_success_or_informational_http_error_shape_invalid(self):
        for code in (100,103,200,204,206,299):
            self.assertEqual(self.fake(error=self.err(code)),(1,{'error_code':'INVALID_RESPONSE'}))
    def test_stable_actual_non_success_receipts_preserved(self):
        for code,kind in ((301,'HTTP_ERROR'),(429,'RATE_LIMITED'),(503,'HTTP_ERROR')):
            self.assertEqual(self.fake(error=self.err(code)),(1,{'http_status':code,'error_code':kind}))
