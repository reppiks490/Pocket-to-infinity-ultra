"""Advisory descriptors and queries require ordinary JSON text keys/values."""
import unittest
import intent_retrieval as m
import intent_prefix as p
class ForeignText(str):pass
def row():return {"id":1,"name":"fixture.read","aliases":["lookup"],"description":"test fixture","state":"declared"}
class OrdinaryInput(unittest.TestCase):
    def test_nonordinary_descriptor_key_refused(self):
        r={ForeignText(k) if k=="name" else k:v for k,v in row().items()}
        for f in (lambda:m.rank("fixture.read",[r]),lambda:m.prepare([r]),lambda:p.prepare_prefix([r])):
            with self.assertRaises(ValueError):f()
    def test_nonordinary_scalar_values_refused(self):
        for field in ("name","description","state","aliases"):
            r=row();r[field]=[ForeignText("lookup")] if field=="aliases" else ForeignText(r[field])
            with self.subTest(field=field):
                with self.assertRaises(ValueError):m.prepare([r])
    def test_query_requires_exact_scalar_and_positive_ordinary_text(self):
        rows=[row()]
        for f in (lambda:m.rank(ForeignText("fixture.read"),rows),lambda:m.prepare(rows).rank(ForeignText("fixture.read")),lambda:p.prepare_prefix(rows).rank(ForeignText("fixture.read"))):
            with self.assertRaises(ValueError):f()
        result=m.prepare(rows).rank("fixture.read")
        self.assertEqual(result["suggested_id"],1)
        self.assertFalse(result["invocation_authorized"])
