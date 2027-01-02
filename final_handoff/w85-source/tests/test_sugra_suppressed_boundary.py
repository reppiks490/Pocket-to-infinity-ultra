"""Fake context manager controls: failed final identity cannot become payload."""
import contextlib
import io
import json
import unittest
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener

class SuppressedBoundary(unittest.TestCase):
    def call(self,mutation=None,suppress=False):
        opener=fixture_opener()
        context=opener.open.return_value
        context.__exit__.return_value=suppress
        response=context.__enter__.return_value
        def decode(_):
            if mutation=="status":response.status=206
            if mutation=="target":
                response.geturl.side_effect=None
                response.geturl.return_value="https://fixture.invalid/other"
            return {"fixture":True}
        with patch.object(m.urllib.request,"build_opener",return_value=opener),patch.object(m,"read_json_response",side_effect=decode) as adapter,contextlib.redirect_stdout(io.StringIO()) as out:
            try:m.fetch("/fixture",auth=False);code=0
            except SystemExit as err:code=err.code
        self.assertEqual(opener.open.call_count,1)
        self.assertEqual(adapter.call_count,1)
        context.__exit__.assert_called_once()
        return code,json.loads(out.getvalue())
    def test_suppressed_partial_refusal_never_returns_payload(self):
        self.assertEqual(self.call("status",True),(1,{"error_code":"INVALID_RESPONSE"}))
    def test_suppressed_target_refusal_never_returns_payload(self):
        self.assertEqual(self.call("target",True),(1,{"error_code":"INVALID_RESPONSE"}))
    def test_valid_response_with_suppression_capable_context_still_passes(self):
        self.assertEqual(self.call(None,True),(0,{"fixture":True}))
