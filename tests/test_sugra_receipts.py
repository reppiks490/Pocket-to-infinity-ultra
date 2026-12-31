import contextlib,importlib.util,io,json,pathlib,sys,types,unittest,urllib.error
from unittest.mock import patch,MagicMock
ROOT=pathlib.Path(__file__).resolve().parents[1]
with patch.dict(sys.modules,{"dynamic_credentials":types.SimpleNamespace(add_surrogate_to_request=lambda *a,**k:None,read_json_response=lambda r:None)}):
    spec=importlib.util.spec_from_file_location("sugra_fixture",ROOT/"connectors/sugra/bin/sugra.py")
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
def fixture_opener():
    from email.message import Message
    opener=MagicMock()
    response=opener.open.return_value.__enter__.return_value
    response.status=200
    response.headers=Message()
    response.geturl.side_effect=lambda:opener.open.call_args.args[0].full_url
    return opener
class ConnectorReceipts(unittest.TestCase):
    def fake(self,value=None,error=None):
        opener=fixture_opener()
        if error: opener.open.side_effect=error
        with patch.object(m.urllib.request,"build_opener",return_value=opener),patch.object(m,"read_json_response",return_value=value),contextlib.redirect_stdout(io.StringIO()) as out:
            try: m.fetch("/fixture",auth=False); code=0
            except SystemExit as e: code=e.code
        self.assertEqual(opener.open.call_count,1)
        return code,json.loads(out.getvalue())
    def test_small_success(self):
        self.assertEqual(self.fake({"data":[1]}),(0,{"data":[1]}))
    def test_oversized_valid_structured_refusal(self):
        code,value=self.fake({"data":"x"*9000})
        self.assertEqual(code,1);self.assertEqual(value["error_code"],"OUTPUT_LIMIT")
        self.assertNotIn("data",value)
    def test_http_error_no_raw_payload(self):
        err=urllib.error.HTTPError("https://example.invalid/fixture",429,"fixture",None,io.BytesIO(b"private fixture marker"))
        code,value=self.fake(error=err)
        self.assertEqual(code,1);self.assertEqual(value["http_status"],429)
        self.assertNotIn("body",value)
    def test_broker_refuses_without_transport(self):
        opener=fixture_opener()
        with patch.object(m,"add_surrogate_to_request",side_effect=RuntimeError("synthetic private marker")),patch.object(m.urllib.request,"build_opener",return_value=opener),contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit) as err:
                m.fetch("/fixture",auth=True)
        self.assertEqual(err.exception.code,1)
        self.assertEqual(json.loads(out.getvalue()),{"error_code":"CREDENTIAL_UNAVAILABLE"})
        opener.open.assert_not_called()
    def test_missing_adapter_refuses_before_transport(self):
        with patch.object(m,"read_json_response",None),patch.object(m.urllib.request,"build_opener") as opener,contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit) as err:
                m.fetch("/fixture",auth=False)
        self.assertEqual(err.exception.code,1)
        self.assertEqual(json.loads(out.getvalue()),{"error_code":"ADAPTER_UNAVAILABLE"})
        opener.assert_not_called()
    def test_network_error_without_raw_detail(self):
        code,value=self.fake(error=urllib.error.URLError("synthetic private marker"))
        self.assertEqual((code,value),(1,{"error_code":"TRANSPORT_UNAVAILABLE"}))
    def test_timeout_without_raw_detail(self):
        code,value=self.fake(error=TimeoutError("synthetic private marker"))
        self.assertEqual((code,value),(1,{"error_code":"TRANSPORT_UNAVAILABLE"}))
    def test_redirect_remains_refused(self):
        with self.assertRaises(m.RedirectRefused):
            m.NoRedirect().redirect_request()
        self.assertEqual(self.fake(error=m.RedirectRefused("synthetic marker")),(1,{"error_code":"REDIRECT_REFUSED"}))
    def test_invalid_path_refuses_before_credential_or_transport(self):
        for path in (None, "", "relative", "//other.invalid/path", "/a#fragment", "/a\\b", "/a\r\n", "/a b", "/café"):
            with self.subTest(path=path), patch.object(m,"add_surrogate_to_request") as broker, patch.object(m.urllib.request,"build_opener") as transport, contextlib.redirect_stdout(io.StringIO()) as out:
                with self.assertRaises(SystemExit) as err:
                    m.fetch(path,auth=True)
                self.assertEqual(err.exception.code,1)
                self.assertEqual(json.loads(out.getvalue()),{"error_code":"INVALID_PATH"})
                broker.assert_not_called()
                transport.assert_not_called()
    def test_encoded_path_query_preserved(self):
        opener=fixture_opener()
        with patch.object(m.urllib.request,"build_opener",return_value=opener),patch.object(m,"read_json_response",return_value={}),patch.object(m,"add_surrogate_to_request") as broker,contextlib.redirect_stdout(io.StringIO()):
            m.fetch("/api/v1/fixture?q=a%20b",auth=True)
        req=opener.open.call_args.args[0]
        self.assertEqual(req.full_url,m.BASE+"/api/v1/fixture?q=a%20b")
        broker.assert_called_once()
    def test_invalid_percent_encoding_refused_before_broker(self):
        for path in ("/a%", "/a%0", "/a%GG", "/a%00", "/a%0D%0a", "/a%7f"):
            with self.subTest(path=path), patch.object(m,"add_surrogate_to_request") as broker, patch.object(m.urllib.request,"build_opener") as transport, contextlib.redirect_stdout(io.StringIO()) as out:
                with self.assertRaises(SystemExit) as err:
                    m.fetch(path,auth=True)
                self.assertEqual(err.exception.code,1)
                self.assertEqual(json.loads(out.getvalue()),{"error_code":"INVALID_PATH"})
                broker.assert_not_called()
                transport.assert_not_called()
    def test_adapter_decode_failures_are_redacted_and_closed(self):
        for error in (KeyError("synthetic marker"),SystemExit("synthetic marker"),ValueError("synthetic marker")):
            with self.subTest(error=type(error).__name__):
                opener=fixture_opener()
                with patch.object(m.urllib.request,"build_opener",return_value=opener),patch.object(m,"read_json_response",side_effect=error),contextlib.redirect_stdout(io.StringIO()) as out:
                    with self.assertRaises(SystemExit) as err: m.fetch("/fixture",auth=False)
                    self.assertEqual(err.exception.code,1)
                    self.assertEqual(json.loads(out.getvalue()),{"error_code":"INVALID_RESPONSE"})
                    opener.open.return_value.__exit__.assert_called_once()
    def test_nonfinite_adapter_response_refused(self):
        self.assertEqual(self.fake({"value":float("inf")}), (1,{"error_code":"INVALID_RESPONSE"}))
    def test_broker_must_not_change_request_destination_or_method(self):
        for mutation in ("destination","method","host","selector","host_header"):
            with self.subTest(mutation=mutation):
                def bad_broker(req,*args,**kwargs):
                    if mutation=="destination":req.full_url="https://example.invalid/fixture"
                    elif mutation=="method":req.method="POST"
                    elif mutation=="host":req.host="example.invalid"
                    elif mutation=="selector":req.selector="/other"
                    else:req.add_unredirected_header("Host","example.invalid")
                with patch.object(m,"add_surrogate_to_request",side_effect=bad_broker),patch.object(m.urllib.request,"build_opener") as transport,contextlib.redirect_stdout(io.StringIO()) as out:
                    with self.assertRaises(SystemExit) as err:m.fetch("/fixture",auth=True)
                    self.assertEqual(err.exception.code,1)
                    self.assertEqual(json.loads(out.getvalue()),{"error_code":"REQUEST_CHANGED"})
                    transport.assert_not_called()
    def test_exact_host_header_preserves_read_request(self):
        opener=fixture_opener()
        def broker(req,*args,**kwargs):req.add_header("Host","sugra.ai")
        with patch.object(m.urllib.request,"build_opener",return_value=opener),patch.object(m,"read_json_response",return_value={}),patch.object(m,"add_surrogate_to_request",side_effect=broker),contextlib.redirect_stdout(io.StringIO()):
            m.fetch("/fixture",auth=True)
        self.assertEqual(opener.open.call_args.args[0].get_header("Host"),"sugra.ai")
    def test_transport_setup_exit_does_not_echo_diagnostics(self):
        for error in (KeyError("synthetic marker"),SystemExit("synthetic marker")):
            with self.subTest(error=type(error).__name__):
                self.assertEqual(self.fake(error=error),(1,{"error_code":"INVALID_RESPONSE"}))
    def test_http_error_cleanup_failure_stays_redacted(self):
        err=urllib.error.HTTPError("https://example.invalid",429,"fixture",None,io.BytesIO(b"private marker"))
        with patch.object(err,"close",side_effect=RuntimeError("private fixture")):
            self.assertEqual(self.fake(error=err),(1,{"http_status":429,"error_code":"RATE_LIMITED"}))
    def test_success_is_not_published_before_response_cleanup(self):
        opener=fixture_opener()
        opener.open.return_value.__exit__.side_effect=SystemExit("private fixture")
        with patch.object(m.urllib.request,"build_opener",return_value=opener),patch.object(m,"read_json_response",return_value={"ok":True}),contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit) as err:m.fetch("/fixture",auth=False)
            self.assertEqual(err.exception.code,1)
            self.assertEqual(json.loads(out.getvalue()),{"error_code":"INVALID_RESPONSE"})
    def test_adapter_non_string_keys_cannot_create_duplicate_json_fields(self):
        for value in ({1:"private", "1":"fixture"},{"nested":{True:"private","true":"fixture"}}):
            with self.subTest(value=type(value).__name__):
                self.assertEqual(self.fake(value),(1,{"error_code":"INVALID_RESPONSE"}))
    def test_adapter_depth_and_scalar_type_bounds(self):
        deep=0
        for i in range(41):deep=[deep]
        self.assertEqual(self.fake(deep),(1,{"error_code":"INVALID_RESPONSE"}))
        self.assertEqual(self.fake({"value":("not","JSON")}),(1,{"error_code":"INVALID_RESPONSE"}))
    def test_adapter_node_budget_is_bounded(self):
        code,value=self.fake({"data":[0]*8000})
        self.assertEqual(code,1)
        self.assertEqual(value["error_code"],"OUTPUT_LIMIT")
    def test_oversized_path_refuses_before_broker_or_transport(self):
        with patch.object(m,"add_surrogate_to_request") as broker,patch.object(m.urllib.request,"build_opener") as transport,contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(SystemExit) as err:m.fetch("/"+"x"*4096,auth=True)
            self.assertEqual(err.exception.code,1)
            self.assertEqual(json.loads(out.getvalue()),{"error_code":"INVALID_PATH"})
            broker.assert_not_called();transport.assert_not_called()
    def test_cli_rejects_ignored_arguments_before_transport(self):
        for argv in (["health","unexpected"],["get"],["get","/fixture","unexpected"],[]):
            with self.subTest(argv=argv),patch.object(m,"fetch") as fetch,contextlib.redirect_stdout(io.StringIO()) as out:
                with self.assertRaises(SystemExit) as err:m.main(argv)
                self.assertEqual(err.exception.code,1)
                self.assertEqual(json.loads(out.getvalue()),{"error_code":"INPUT_INVALID"})
                fetch.assert_not_called()
        with patch.object(m,"fetch") as fetch:
            m.main(["health"]);fetch.assert_called_once_with("/health",auth=False)
        with patch.object(m,"fetch") as fetch:
            m.main(["get","/fixture"]);fetch.assert_called_once_with("/fixture",auth=True)
    def test_auth_mode_must_be_explicit_boolean_before_broker_or_transport(self):
        for auth in (None,0,1,"false",[]):
            with self.subTest(auth=auth),patch.object(m,"add_surrogate_to_request") as broker,patch.object(m.urllib.request,"build_opener") as transport,contextlib.redirect_stdout(io.StringIO()) as out:
                transport.side_effect=RuntimeError("fixture")
                with self.assertRaises(SystemExit) as err:m.fetch("/fixture",auth=auth)
                self.assertEqual(err.exception.code,1)
                self.assertEqual(json.loads(out.getvalue()),{"error_code":"INPUT_INVALID"})
                broker.assert_not_called();transport.assert_not_called()

    def test_exact_path_budget_is_admitted_to_fake_transport(self):
        opener=fixture_opener()
        with patch.object(m.urllib.request,"build_opener",return_value=opener),patch.object(m,"read_json_response",return_value={}),patch.object(m,"add_surrogate_to_request") as broker,contextlib.redirect_stdout(io.StringIO()):
            m.fetch("/"+"x"*4095,auth=True)
            broker.assert_called_once();opener.open.assert_called_once()
    def test_invalid_http_status_does_not_echo_adapter_data(self):
        for status in ("synthetic private marker",True,42,600,None):
            with self.subTest(status=status):
                err=urllib.error.HTTPError("https://example.invalid",status,"fixture",None,io.BytesIO(b"private marker"))
                self.assertEqual(self.fake(error=err),(1,{"error_code":"INVALID_RESPONSE"}))
        err=urllib.error.HTTPError("https://example.invalid",503,"fixture",None,io.BytesIO(b"private marker"))
        self.assertEqual(self.fake(error=err),(1,{"http_status":503,"error_code":"HTTP_ERROR"}))
    def test_huge_integer_refuses_before_json_encoder(self):
        with patch.object(m.json,"JSONEncoder") as encoder:
            with self.assertRaises(m.PayloadLimit):
                m.encode_response({"number":10**9000})
            encoder.assert_not_called()
        self.assertIn("123",m.encode_response({"number":123}))
    def test_minimum_combined_text_budget_before_encoder(self):
        with patch.object(m.json,"JSONEncoder") as encoder:
            for value in (["a"*4000,"b"*4000],{"a"*4000:"b"*4000}):
                with self.assertRaises(m.PayloadLimit):m.encode_response(value)
            encoder.assert_not_called()
        value={"text":"a"*7970}
        encoded=m.encode_response(value)
        self.assertLessEqual(len(encoded),8000)
        self.assertEqual(json.loads(encoded),value)

    def test_response_requires_unicode_scalar_text_without_coercion(self):
        for value in ({"text":chr(0xd800)},{chr(0xdfff):"fixture"},{"nested":[chr(0xd800)]}):
            self.assertEqual(self.fake(value),(1,{"error_code":"INVALID_RESPONSE"}))
        self.assertEqual(self.fake({"text":"é😀"}),(0,{"text":"é😀"}))

    def test_nonfinite_response_fails_before_encoder(self):
        with patch.object(m.json,"JSONEncoder") as encoder:
            for value in ({"n":float("nan")},[float("inf")],{"nested":{"n":float("-inf")}}):
                with self.assertRaises(ValueError):m.encode_response(value)
            encoder.assert_not_called()
        self.assertEqual(self.fake({"n":1e-100}),(0,{"n":1e-100}))

if __name__=="__main__": unittest.main()
