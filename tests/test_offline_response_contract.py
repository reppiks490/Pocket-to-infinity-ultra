"""Inert process-response boundary controls; no Node subprocess is launched."""
import contextlib
import io
import json
import subprocess
import unittest
from unittest.mock import patch
import offline_cli as cli

class OfflineResponseContract(unittest.TestCase):
    def run_response(self, raw, code=0, route="offline.describe"):
        captured = io.StringIO()
        with patch.object(cli, "manifest"), patch.object(cli,"node_runtime",return_value="/usr/bin/node"), patch.object(cli.subprocess,"run",return_value=subprocess.CompletedProcess([], code, raw, b"fixture-only")):
            with contextlib.redirect_stdout(captured):
                try:
                    result = cli.local(route, {"id":"ultra.synthetic"})
                except cli.Refusal as exc:
                    result = (exc.code,exc.status)
        return result,captured.getvalue()

    def assert_invalid(self, raw, code=0):
        self.assertEqual(self.run_response(raw,code), (("RUNTIME_RESPONSE_INVALID",4),""))

    def test_duplicate_keys_at_any_depth(self):
        self.assert_invalid(b'{"status":"REFUSED","status":"EXECUTED"}')
        self.assert_invalid(b'{"result":{"count":1,"count":2}}')
    def test_nonfinite(self):
        for raw in (b'{"x":NaN}',b'{"x":Infinity}',b'{"x":1e999}'):
            with self.subTest(raw=raw):
                self.assert_invalid(raw)
    def test_non_utf8_response(self):
        self.assert_invalid('{"x":1}'.encode("utf-16"))
        self.assert_invalid(b'{"x":"\xff"}')
    def test_success_exit_does_not_hide_refusal(self):
        for status in ("REFUSED","PARTIAL","FAILED","STOPPED"):
            with self.subTest(status=status):
                self.assert_invalid(json.dumps({"status":status}).encode())
    def test_failed_exit_does_not_publish_success(self):
        self.assert_invalid(b'{"status":"EXECUTED"}',3)
        self.assert_invalid(b'{"id":"ultra.synthetic"}',3)
    def test_unexpected_process_exit_does_not_publish_payload(self):
        self.assert_invalid(b'{"status":"EXECUTED"}',1)
        self.assert_invalid(b'{"status":"EXECUTED"}',-9)
    def test_legitimate_descriptor_without_status(self):
        out=self.run_response(b'{"id":"ultra.synthetic","output":{"type":"object"}}')
        self.assertEqual(out[0],0)
        self.assertEqual(json.loads(out[1])["id"],"ultra.synthetic")
    def test_legitimate_status_and_refusal_pairs(self):
        for code,status in ((0,"EXECUTED"),(0,"PREFLIGHTED"),(3,"REFUSED"),(3,"PARTIAL")):
            with self.subTest(code=code,status=status):
                out=self.run_response(json.dumps({"status":status}).encode(),code)
                self.assertEqual(out[0],code)
                self.assertEqual(json.loads(out[1])["status"],status)
