"""Synthetic identity invariants include known method/target override headers."""
import contextlib,io,json,unittest
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener

class SemanticHeaders(unittest.TestCase):
    def test_known_method_and_target_overrides_refuse_in_both_stores(self):
        for field in ("X-HTTP-Method-Override","X-HTTP-Method","X-Method-Override","X-Original-URL","X-Rewrite-URL"):
            for store in ("add_header","add_unredirected_header"):
                with self.subTest(field=field,store=store):
                    op=fixture_opener()
                    def broker(req,*a,**k):getattr(req,store)(field,"synthetic")
                    with patch.object(m,"add_surrogate_to_request",side_effect=broker),patch.object(m.urllib.request,"build_opener",return_value=op) as transport,patch.object(m,"read_json_response",return_value={}) as reader,contextlib.redirect_stdout(io.StringIO()) as out:
                        with self.assertRaises(SystemExit):m.fetch("/fixture",True)
                        self.assertEqual(json.loads(out.getvalue()),{"error_code":"REQUEST_CHANGED"})
                        transport.assert_not_called();reader.assert_not_called()
    def test_unrelated_ordinary_fixture_header_preserved(self):
        op=fixture_opener()
        def broker(req,*a,**k):req.add_header("X-Fixture","synthetic")
        with patch.object(m,"add_surrogate_to_request",side_effect=broker),patch.object(m.urllib.request,"build_opener",return_value=op),patch.object(m,"read_json_response",return_value={"ok":True}),contextlib.redirect_stdout(io.StringIO()) as out:
            m.fetch("/fixture",True)
            self.assertEqual(json.loads(out.getvalue()),{"ok":True})
            self.assertEqual(op.open.call_args.args[0].get_header("X-fixture"),"synthetic")
if __name__=="__main__":unittest.main()
