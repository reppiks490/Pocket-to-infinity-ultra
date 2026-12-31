import json,pathlib,subprocess,sys,unittest
HERE=pathlib.Path(__file__).resolve().parent
class CustodyTests(unittest.TestCase):
    def test_full_frozen_layer(self):
        result=subprocess.run([sys.executable,"-B",str(HERE/"verify_release.py")],capture_output=True,check=True,timeout=30)
        r=json.loads(result.stdout)
        self.assertEqual(r["new_source_packages"],19)
        self.assertEqual(r["new_nested_members"],217)
        self.assertEqual(r["new_logical_paths"],236)
        self.assertEqual(r["prior_logical_paths"],844)
        self.assertEqual(r["cumulative_logical_paths"],1080)
        self.assertEqual(r["cumulative_source_packages"],98)
        self.assertEqual(r["collisions"],[])
    def test_tampered_archive_refused(self):
        import verify_release
        spec=json.loads((HERE/"SOURCE-PINS.json").read_text())["sources"][0]
        raw=(HERE/"originals"/spec["name"]).read_bytes()
        with self.assertRaisesRegex(ValueError,"archive_pin"):verify_release.verify_archive(spec,raw+b"x")
    def test_collision_and_prefix_refused(self):
        import verify_release
        for paths in (["A/file","a/FILE"],["a","a/b"],["x/../y"]):
            with self.assertRaises(ValueError):verify_release.check_paths(paths)
if __name__=="__main__":unittest.main(verbosity=2)
