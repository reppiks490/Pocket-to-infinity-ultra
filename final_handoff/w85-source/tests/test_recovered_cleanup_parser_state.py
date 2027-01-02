import unittest,io,json,contextlib
from unittest.mock import patch
from test_sugra_receipts import m,fixture_opener
class RecoveredCleanupParserState(unittest.TestCase):
    def test_declared_post_cleanup_counter_conflict(self):
        for after in (None,True,1):
            op=fixture_opener();r=op.open.return_value
            r.headers['Content-Length']='4'
            r.length=4
            def adapter(reply):reply.length=0;return True
            def cleanup(*a):r.length=after;return False
            r.__exit__.side_effect=cleanup
            with patch.object(m.urllib.request,'build_opener',return_value=op),patch.object(m,'read_json_response',side_effect=adapter),contextlib.redirect_stdout(io.StringIO()) as out:
                with self.assertRaises(SystemExit):m.fetch('/fixture',False)
            self.assertEqual(json.loads(out.getvalue()),{'error_code':'INVALID_RESPONSE'})
