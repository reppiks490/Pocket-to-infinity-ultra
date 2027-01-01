import contextlib,io,json,unittest
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener
class HeaderBudget(unittest.TestCase):
    def run_broker(self,broker,success=False):
        op=fixture_opener()
        with patch.object(m,'add_surrogate_to_request',side_effect=broker),patch.object(m.urllib.request,'build_opener',return_value=op) as transport,patch.object(m,'read_json_response',return_value={'ok':True}) as reader,contextlib.redirect_stdout(io.StringIO()) as out:
            if success:
                m.fetch('/fixture',True);self.assertEqual(json.loads(out.getvalue()),{'ok':True});self.assertEqual(reader.call_count,1)
            else:
                with self.assertRaises(SystemExit):m.fetch('/fixture',True)
                self.assertEqual(json.loads(out.getvalue()),{'error_code':'REQUEST_CHANGED'})
                transport.assert_not_called();reader.assert_not_called()
    def test_header_count_excess_refuses(self):
        def broker(req,*a,**kw):
            for i in range(129):req.add_header('X-Fixture-'+str(i),'a')
        self.run_broker(broker)
    def test_header_size_and_nonordinary_values_refused(self):
        for value in ('x'*65537,True,chr(0xd800)):
            def broker(req,*a,**kw):req.add_header('X-Fixture-Auth',value)
            with self.subTest(kind=type(value),size=len(value) if type(value) is str else None):self.run_broker(broker)
    def test_bounded_credential_and_ordinary_headers_preserved(self):
        def broker(req,*a,**kw):
            req.add_unredirected_header('X-Fixture-Auth','x'*4096)
            req.add_header('X-Fixture-Route','synthetic')
        self.run_broker(broker,True)
