import unittest,io,contextlib,json
from unittest.mock import patch
import pocket
class RecoveredSingleEncoding(unittest.TestCase):
    def test_exact_wire_without_whole_array_encoding(self):
        selected=[{'x':'😀é "'},{'n':0},{}]
        expected=json.dumps(selected,ensure_ascii=True,allow_nan=False)+'\n'
        orig=json.dumps
        def guard(value,*a,**kw):
            self.assertFalse(isinstance(value,list),'whole array encoded again')
            return orig(value,*a,**kw)
        with patch.object(pocket.json,'dumps',side_effect=guard),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pocket.search_output(selected),0)
        self.assertEqual(out.getvalue(),expected)
    def test_failed_late_row_has_no_prefix(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises((ValueError,pocket.Refusal)):pocket.search_output([{'x':1},{'x':float('nan')}])
        self.assertEqual(out.getvalue(),'')
