"""Corrupt/unavailable catalog paths are not genuine absent-catalog browse."""
import os,pathlib,tempfile,unittest
import test_search_fallback_input as fixture
import pocket
class SearchPresence(unittest.TestCase):
    setUp=fixture.FallbackSearch.setUp
    run_search=fixture.FallbackSearch.run_search
    def test_nonregular_or_dangling_path_fails_before_local_discovery(self):
        for kind in ('directory','dangling','fifo'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as tmp:
                self.db=pathlib.Path(tmp)/'catalog.sqlite'
                if kind=='directory':self.db.mkdir()
                elif kind=='dangling':self.db.symlink_to(self.db.parent/'missing')
                else:os.mkfifo(self.db)
                with self.assertRaises(pocket.Refusal) as err:self.run_search('fixture',None,10)
                self.assertEqual(err.exception.code,'CATALOG_UNAVAILABLE')
                self.last_manifest.assert_not_called()
    def test_absent_catalog_keeps_offline_only(self):
        self.assertIn('ultra.fixture',self.run_search('fixture',None,10)[1])
    def test_lstat_permission_error_is_not_absence(self):
        from unittest.mock import patch
        with patch.object(pathlib.Path,'lstat',side_effect=PermissionError('fixture')):
            with self.assertRaises(pocket.Refusal) as err:self.run_search('fixture',None,10)
            self.assertEqual(err.exception.code,'CATALOG_UNAVAILABLE')
            self.last_manifest.assert_not_called()
