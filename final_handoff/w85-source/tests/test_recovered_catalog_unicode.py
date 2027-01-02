import random,unittest
import pocket
class RecoveredCatalogUnicode(unittest.TestCase):
    def test_exact_oracle(self):
        rng=random.Random(79)
        vals=[None,42,'',' ','fixture','😀'*3000,'a'*10000+'\x9f']
        vals+=['a'+chr(i) for i in range(256)]
        vals+=[''.join(chr(rng.randrange(0x110000)) for _ in range(rng.randrange(20))) for _ in range(5000)]
        for v in vals:
            expected=int(isinstance(v,str) and bool(v.strip()) and not any(ord(c)<32 or 127<=ord(c)<=159 for c in v))
            self.assertEqual(pocket.catalog_identity_valid(v),expected)
