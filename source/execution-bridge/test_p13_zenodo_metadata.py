import unittest
from universe_rest import execute
from pocket_executor import ProviderError
BASE={"id":15639576,"metadata":{"title":"Dataset example"},"doi":None}
class RecordMetadata(unittest.TestCase):
 def test_positive_nullable_doi(self):
  self.assertEqual(execute("zenodo.record",{"id":15639576},lambda *_:BASE)["records"],{"id":15639576,"metadata.title":"Dataset example","doi":None})
 def test_missing_mismatched(self):
  for row in ({"metadata":{"title":"Dataset example"}},{"id":15639576},{"id":15639577,"metadata":{"title":"Other dataset"}},{"id":15639576,"metadata":{"title":" "}},{"id":"15639576","metadata":{"title":"Wrong ID type"}}):
   with self.subTest(row=row),self.assertRaises(ProviderError):execute("zenodo.record",{"id":15639576},lambda *_:row)
if __name__=="__main__":unittest.main()
