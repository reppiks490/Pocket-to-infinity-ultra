"""Broker credentials must not introduce known routing/forwarding authority."""
import contextlib,io,json,unittest
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener
class ForwardingHeaders(unittest.TestCase):
    def test_forwarding_and_proxy_credentials_refuse_before_transport(self):
        for field in ('Forwarded','X-Forwarded-Host','X-Forwarded-Proto','X-Forwarded-Port','X-Forwarded-Prefix','X-Forwarded-For','X-Original-Host','X-Original-URI','X-Original-Method','X-Real-IP','Proxy-Authorization'):
            for store in ('add_header','add_unredirected_header'):
                with self.subTest(field=field,store=store):
                    op=fixture_opener()
                    def broker(req,*a,**kw):getattr(req,store)(field,'synthetic')
                    with patch.object(m,'add_surrogate_to_request',side_effect=broker),patch.object(m.urllib.request,'build_opener',return_value=op) as transport,patch.object(m,'read_json_response',return_value={}) as reader,contextlib.redirect_stdout(io.StringIO()) as out:
                        with self.assertRaises(SystemExit):m.fetch('/fixture',True)
                        self.assertEqual(json.loads(out.getvalue()),{'error_code':'REQUEST_CHANGED'})
                        transport.assert_not_called();reader.assert_not_called()
    def test_ordinary_mock_origin_auth_header_preserved(self):
        op=fixture_opener()
        def broker(req,*a,**kw):req.add_unredirected_header('Authorization','fixture-only')
        with patch.object(m,'add_surrogate_to_request',side_effect=broker),patch.object(m.urllib.request,'build_opener',return_value=op),patch.object(m,'read_json_response',return_value={'ok':True}),contextlib.redirect_stdout(io.StringIO()) as out:
            m.fetch('/fixture',True)
            self.assertEqual(json.loads(out.getvalue()),{'ok':True})
