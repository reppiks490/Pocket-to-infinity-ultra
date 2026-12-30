import unittest
from universe_rest import execute,validate
from pocket_executor import ProviderError
BASE={"title":"VAT rates","base_path":"/vat-rates","public_updated_at":None,"document_type":"guide","locale":"en","publishing_app":"publisher"}
class Metadata(unittest.TestCase):
 def test_valid(self):
  self.assertEqual(execute("govuk.content_metadata",{"slug":"vat-rates"},lambda *_:BASE)["records"],BASE)
 def test_incomplete(self):
  for field in ("base_path","title","document_type"):
   with self.subTest(field=field),self.assertRaises(ProviderError):
    execute("govuk.content_metadata",{"slug":"vat-rates"},lambda *_:{k:v for k,v in BASE.items() if k!=field})
 def test_mismatched_and_invalid(self):
  for row in ({**BASE,"base_path":"/income-tax"},{**BASE,"title":""},{**BASE,"document_type":None}):
   with self.subTest(row=row),self.assertRaises(ProviderError):
    execute("govuk.content_metadata",{"slug":"vat-rates"},lambda *_:row)
if __name__=="__main__":unittest.main()
