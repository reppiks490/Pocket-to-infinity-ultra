"""Directional closed-flat synthetic schema compatibility, no real route."""
import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import schema_compatibility as c

def f(kind="integer",required=True,nullable=False):
    return dict(kind=kind,required=required,nullable=nullable)

def contract(req=None,res=None):return {"request":req or {"count":f()},"result":res or {"count":f()}}

class SchemaCompatibility(unittest.TestCase):
    def compare(self,old,new):
        r=c.compare(old,new,"a"*40,"b"*40)
        self.assertFalse(r["invocation_authorized"])
        self.assertFalse(r["execution_authorized"])
        for side in ("request","result"):
            for issue in r[side]["issues"]:
                self.assertEqual(issue["source_status"],"SHAPE_CHECKED")
                self.assertEqual(issue["destination_status"],"REFUSED")
                self.assertEqual(len(issue["witness_sha256"]),64)
            self.assertEqual(r[side]["breaking_count"],len(r[side]["issues"]))
        return r
    def test_optional_request_addition_is_compatible_result_addition_not(self):
        old=contract()
        new=contract({"count":f(),"note":f("string",False)},{"count":f(),"note":f("string",False)})
        r=self.compare(old,new)
        self.assertEqual(r["request"]["status"],"SUBSET_CHECKED")
        self.assertEqual(r["result"]["issues"][0]["kind"],"FIELD_REMOVED")
    def test_required_request_addition_and_required_result_removal(self):
        r=self.compare(contract(res={"count":f(),"note":f("string")}),
                       contract(req={"count":f(),"note":f("string")}))
        self.assertEqual(r["request"]["issues"][0]["kind"],"REQUIRED_FIELD_ADDED")
        self.assertEqual(r["result"]["issues"][0]["kind"],"REQUIRED_FIELD_ADDED")
    def test_type_widening_direction(self):
        r=self.compare(contract(),contract({"count":f("number")},{"count":f("number")}))
        self.assertEqual(r["request"]["status"],"SUBSET_CHECKED")
        self.assertEqual(r["result"]["issues"][0]["kind"],"TYPE_NARROWED_OR_CHANGED")
    def test_nullability_direction(self):
        r=self.compare(contract({"count":f(nullable=True)},{"count":f()}),
                       contract({"count":f()},{"count":f(nullable=True)}))
        self.assertEqual(r["request"]["issues"][0]["kind"],"NULLABILITY_NARROWED")
        self.assertEqual(r["result"]["issues"][0]["kind"],"NULLABILITY_NARROWED")
    def test_optional_to_required_and_removed_optional(self):
        old=contract({"count":f(required=False),"note":f("string",False)})
        new=contract({"count":f(required=True)})
        r=self.compare(old,new)
        self.assertEqual({i["kind"] for i in r["request"]["issues"]},{"FIELD_BECAME_REQUIRED","FIELD_REMOVED"})
    def test_exact_schema_identity_still_no_authentication(self):
        r=self.compare(contract(),contract())
        self.assertEqual(r["status"],"SYNTHETIC_SUBSETS_CHECKED")
        self.assertFalse(r["source_authenticity_verified"])
    def test_invalid_schema_and_source_pin_fail(self):
        for old,source in [(contract({"count":f(required=1)}),"a"*40),(contract(),"invalid")]:
            with self.assertRaises(ValueError):c.compare(old,contract(),source,"b"*40)
    def test_unicode_name_hash_not_raw_echo(self):
        a=contract({"café":f("string")});b=contract({"other":f("string")})
        r=self.compare(a,b)
        self.assertNotIn("café",repr(r))
        self.assertNotIn("other",repr(r))
