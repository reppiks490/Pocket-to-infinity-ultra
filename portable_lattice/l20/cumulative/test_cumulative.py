import io
import unittest
import zipfile
from pathlib import Path
import verify_cumulative as v

def make(entries):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:
        for name,data,mode in entries:
            i=zipfile.ZipInfo(name); i.create_system=3; i.external_attr=mode<<16
            z.writestr(i,data)
    return b.getvalue()

class CumulativeTests(unittest.TestCase):
    def test_real_inventory(self):
        inventory=v.preflight(Path(__file__).resolve().parent)
        self.assertEqual(len(inventory),23)
        self.assertEqual(sum(x['methods'] for x in v.FIXED),193)
        self.assertEqual(sum(len(x['fixtures']) for x in v.FIXED),22)

    def test_paths_refused(self):
        for name in ('../escape','/absolute','x/../a','a\\b','C:/a','a//b','a/./b','a/'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                v.inventory(make([(name,b'x',0o100644)]))

    def test_links_and_special_refused(self):
        for mode in (0o120777,0o010644,0o040755):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                v.inventory(make([('a',b'x',mode)]))

    def test_collisions_refused(self):
        for names in (('a','a'),('A','a'),('a','a/b'),('A','a/b'),('A/x','a/y')):
            with self.subTest(names=names), self.assertRaises(ValueError):
                v.inventory(make([(n,b'x',0o100644) for n in names]))

    def test_size_bound(self):
        with self.assertRaises(ValueError):
            v.inventory(make([('a',b'x'*(v.MAX_MEMBER+1),0o100644)]))

    def test_crc_refusal(self):
        raw=make([('a',b'unique payload',0o100644)])
        with self.assertRaises(ValueError):
            v.inventory(raw.replace(b'unique payload',b'broken payload',1))

    def test_pin_failure(self):
        with self.assertRaises(ValueError):
            v.check_archive(b'not archive',{'sha256':'0'*64,'bytes':11,'members':{}})

if __name__=='__main__':unittest.main()
