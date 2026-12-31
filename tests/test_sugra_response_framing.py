"""Declared Content-Length framing controls; fake adapters/transports only."""
import contextlib,io,json,unittest
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener

class DeclaredLength(unittest.TestCase):
    def call(self,lengths=("16",),before=16,after=0,transfer=None,suppress=False,change_header=False):
        opener=fixture_opener();context=opener.open.return_value;context.__exit__.return_value=suppress
        reply=context.__enter__.return_value;reply.length=before
        for n in lengths:reply.headers["Content-Length"]=n
        if transfer is not None:reply.headers["Transfer-Encoding"]=transfer
        def decode(_):
            reply.length=after
            if change_header:reply.headers.replace_header("Content-Length","17")
            return {"fixture":True}
        with patch.object(m.urllib.request,"build_opener",return_value=opener),patch.object(m,"read_json_response",side_effect=decode) as reader,contextlib.redirect_stdout(io.StringIO()) as out:
            try:m.fetch("/fixture",auth=False);code=0
            except SystemExit as e:code=e.code
        return code,json.loads(out.getvalue()),reader.call_count
    def test_unconsumed_declared_body_refuses_after_adapter(self):
        self.assertEqual(self.call(after=3),(1,{"error_code":"INCOMPLETE_RESPONSE"},1))
        self.assertEqual(self.call(after=3,suppress=True),(1,{"error_code":"INVALID_RESPONSE"},1))
    def test_ambiguous_or_invalid_length_refuses_before_adapter(self):
        for args in ({"lengths":("16","16")},{"lengths":("16, 17",)},
                     {"lengths":("-1",)},{"lengths":("16",),"transfer":"chunked"},
                     {"before":15},{"before":True}):
            with self.subTest(args=args):
                self.assertEqual(self.call(**args),(1,{"error_code":"INVALID_RESPONSE"},0))
    def test_declaration_changed_during_read_refuses(self):
        self.assertEqual(self.call(change_header=True),(1,{"error_code":"INVALID_RESPONSE"},1))
    def test_exact_length_consumed_and_unknown_framing_legacy(self):
        self.assertEqual(self.call(),(0,{"fixture":True},1))
        self.assertEqual(self.call(lengths=(),before=None,after=None),(0,{"fixture":True},1))

    def test_standard_library_in_memory_response_tracks_remaining_length(self):
        from http.client import HTTPResponse
        from unittest.mock import Mock
        sock=Mock()
        sock.makefile.return_value=io.BytesIO(b"HTTP/1.1 200 OK\r\nContent-Length: 4\r\n\r\ntrue")
        with contextlib.closing(HTTPResponse(sock)) as reply:
            reply.begin()
            length=m.declared_length(reply)
            self.assertEqual(length,4)
            m.verify_declared_length(reply,length)
            self.assertEqual(reply.read(2),b"tr")
            with self.assertRaises(m.ResponseRefused) as err:
                m.verify_declared_length(reply,length,consumed=True)
            self.assertEqual(err.exception.code,"INCOMPLETE_RESPONSE")
            self.assertEqual(reply.read(2),b"ue")
            m.verify_declared_length(reply,length,consumed=True)
