import unittest
import reference_provenance as r
class URLControl(unittest.TestCase):
    def test_encoded_ascii_controls_refused(self):
        for code in ['00','01','09','0A','0d','1f','7F']:
            with self.subTest(code=code),self.assertRaises(ValueError):r.normalize_fixture_url('https://name.invalid/item%'+code)
    def test_dns_total_host_length_refused(self):
        host='.'.join(['a'*63]*4)+'.invalid'
        with self.assertRaises(ValueError):r.normalize_fixture_url('https://'+host+'/x')
        self.assertEqual(r.normalize_fixture_url('https://'+'a'*63+'.invalid/x'),'https://'+'a'*63+'.invalid/x')
    def test_reserved_percent_escapes_not_recursively_decoded(self):
        self.assertEqual(r.normalize_fixture_url('https://name.invalid/%2f%2500%7e'),'https://name.invalid/%2F%2500~')
