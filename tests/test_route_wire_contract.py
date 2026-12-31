"""Synthetic JSON wire shape checks, independent inert Node number oracle."""
import json,pathlib,shutil,subprocess,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import route_wire_contract as wire

SCHEMA={"count":{"kind":"integer","required":True,"nullable":False},
        "label":{"kind":"string","required":True,"nullable":False},
        "weight":{"kind":"number","required":False,"nullable":True},
        "flag":{"kind":"boolean","required":False,"nullable":False}}

class WireContract(unittest.TestCase):
    def check(self,raw,expected):
        r=wire.check_wire(raw,SCHEMA)
        self.assertEqual(r["status"],expected)
        self.assertFalse(r["execution_authorized"])
        self.assertFalse(r["invocation_authorized"])
        self.assertNotIn("arguments",r)
        return r
    def test_safe_json_integer_and_unicode(self):
        self.check('{"count":9007199254740991,"label":"café 😀","weight":0.25,"flag":true}',"SHAPE_CHECKED")
    def test_unsafe_integer_loss_independently_reproduced(self):
        raw='{"count":9007199254740993,"label":"fixture"}'
        self.assertEqual(json.loads(raw)["count"],9007199254740993)
        js=subprocess.check_output([shutil.which("node"),"-e","let s=require('fs').readFileSync(0,'utf8');process.stdout.write(String(JSON.parse(s).count))"],input=raw.encode(),timeout=5,env={"PATH":"/usr/bin:/bin"})
        self.assertEqual(js,b"9007199254740992")
        self.assertEqual(self.check(raw,"REFUSED")["reason"],"UNSAFE_INTEGER")
    def test_lexical_integer_contract_does_not_coerce_bool_or_float(self):
        for count in ("true","1.0","1e0","-0"):
            with self.subTest(count=count):self.check('{"count":'+count+',"label":"fixture"}',"REFUSED")
    def test_missing_extra_null_and_duplicate_are_distinct(self):
        cases=[('{"count":1}',"MISSING_FIELD"),
               ('{"count":1,"label":"fixture","extra":0}',"UNKNOWN_FIELD"),
               ('{"count":1,"label":null}',"NULL_NOT_ALLOWED"),
               ('{"count":1,"label":"fixture","count":2}',"INVALID_JSON")]
        for raw,reason in cases:
            self.assertEqual(self.check(raw,"REFUSED")["reason"],reason)
        self.check('{"count":1,"label":"fixture","weight":null}',"SHAPE_CHECKED")
    def test_nonfinite_and_underflow(self):
        for n in ("1e309","1e-999","NaN","Infinity"):
            self.check('{"count":1,"label":"fixture","weight":'+n+'}',"REFUSED")
    def test_invalid_unicode_refuses_without_raw_text(self):
        r=self.check(r'{"count":1,"label":"\ud800"}',"REFUSED")
        self.assertNotIn("label",r)
    def test_raw_input_and_schema_pins(self):
        a=self.check('{"count":1,"label":"fixture"}',"SHAPE_CHECKED")
        b=self.check('{ "count":1,"label":"fixture"}',"SHAPE_CHECKED")
        self.assertNotEqual(a["wire_sha256"],b["wire_sha256"])
        self.assertEqual(a["schema_sha256"],b["schema_sha256"])
    def test_invalid_schema_refuses_not_inferred(self):
        r=wire.check_wire('{"count":1}',{"count":{"kind":"integer","required":1,"nullable":False}})
        self.assertEqual(r["status"],"REFUSED")
        self.assertFalse(r["execution_authorized"])
