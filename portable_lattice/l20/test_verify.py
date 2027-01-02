"""Tests of refusal, not arbitrary dispatch."""
import pathlib
import shutil
import tempfile
import unittest
from unittest.mock import patch
from portable_lattice.l20 import verify

class VerifyTests(unittest.TestCase):
    def test_clean(self):
        data=verify.validate(verify.ROOT)
        self.assertEqual(len(data['source_zip_sha256']),20)

    def check_bad(self,edit):
        with tempfile.TemporaryDirectory() as tmp:
            dst=pathlib.Path(tmp)/'pack'
            shutil.copytree(verify.ROOT,dst)
            edit(dst)
            with patch.object(verify.subprocess,'run') as call:
                with self.assertRaises(ValueError):
                    verify.run_acceptance(dst)
                call.assert_not_called()

    def test_tamper(self):
        self.check_bad(lambda p:(p/'portable_lattice/l01/schema_drift.py').write_text('raise RuntimeError()'))
    def test_missing(self):
        self.check_bad(lambda p:(p/'portable_lattice/l02/example.json').unlink())
    def test_extra_dispatch(self):
        self.check_bad(lambda p:(p/'unexpected.py').write_text('raise RuntimeError()'))
    def test_manifest_rewrite(self):
        self.check_bad(lambda p:(p/'portable_lattice/l20/SOURCE_MANIFEST.json').write_text('{}'))
    def test_symlink(self):
        def edit(p):
            f=p/'portable_lattice/l01/schema_drift.py'; copy=p/'copied';f.rename(copy);f.symlink_to(copy)
        self.check_bad(edit)

if __name__=='__main__':unittest.main()
