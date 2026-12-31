import io
import unittest
import warnings
import zipfile
from pathlib import Path
import verify_capsule as v

def make(entries):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
        for name,data,mode in entries:
            i=zipfile.ZipInfo(name);i.create_system=3;i.external_attr=mode<<16
            with warnings.catch_warnings():
                warnings.simplefilter('ignore',UserWarning);z.writestr(i,data)
    return b.getvalue()

class CapsuleTests(unittest.TestCase):
    def test_exact_real_recursive_inventory(self):
        records=v.preflight(Path(__file__).resolve().parent)
        self.assertEqual(len(records),25)
        self.assertEqual(sum(v.tree_count(p['tree']) for p,b in records),54)
        self.assertEqual(sum(r['methods'] for r in v.FIXED),147)
        self.assertEqual(sum(len(r['fixtures']) for r in v.FIXED),21)

    def test_unsafe_paths(self):
        for name in ('../a','/a','C:/a','a\\b','a//b','a/./b','a/'):
            with self.subTest(name=name),self.assertRaises(ValueError):
                v.inventory(make([(name,b'x',0o100644)]))

    def test_collisions(self):
        for names in (('a','a'),('A','a'),('a','a/b'),('A','a/b'),('A/x','a/y')):
            with self.subTest(names=names),self.assertRaises(ValueError):
                v.inventory(make([(n,b'x',0o100644) for n in names]))

    def test_nonregular(self):
        for mode in (0o120777,0o040755,0o010644):
            with self.subTest(mode=mode),self.assertRaises(ValueError):
                v.inventory(make([('a',b'x',mode)]))

    def test_expansion_member_bound(self):
        with self.assertRaises(ValueError):
            v.inventory(make([('a',b'x'*(v.MAX_MEMBER+1),0o100644)]))

    def test_recursive_crc(self):
        inner=make([('a',b'unique payload',0o100644)])
        corrupted=inner.replace(b'unique payload',b'broken payload',1)
        outer=make([('inner.zip',corrupted,0o100644)])
        with self.assertRaises(ValueError):v.inventory(outer)

    def test_nested_member_depth(self):
        b=make([('a',b'x',0o100644)])
        for _ in range(v.MAX_DEPTH+1):b=make([('n.zip',b,0o100644)])
        with self.assertRaises(ValueError):v.inventory(b)

    def test_pinned_tree_mismatch(self):
        raw=make([('a',b'x',0o100644)])
        p={'bytes':len(raw),'sha256':v.sha(raw),'tree':v.inventory(raw)}
        p['tree']['members']['a']['sha256']='0'*64
        with self.assertRaises(ValueError):v.check_archive(raw,p)

if __name__=='__main__':unittest.main()
