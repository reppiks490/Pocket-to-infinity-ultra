"""Explicit catalog selection is not a standalone offline operation."""
import pathlib,sys,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

class OfflineSelectionContext(unittest.TestCase):
    def test_catalog_kind_never_redirects_to_offline_namespace(self):
        for kind in ("local","remote"):
            for run in (False,True):
                with self.subTest(kind=kind,run=run),patch.object(pocket.core,"local") as local,patch.object(pocket,"mcp_call") as bridge:
                    with self.assertRaises(pocket.Refusal) as err:
                        pocket.bound("ultra.fixture","{}",run,kind)
                    self.assertEqual(err.exception.code,"IDENTITY_CONFLICT")
                    local.assert_not_called();bridge.assert_not_called()
    def test_unselected_offline_plan_is_preserved(self):
        with patch.object(pocket.core,"local",return_value=0) as local,patch.object(pocket,"mcp_call") as bridge:
            self.assertEqual(pocket.bound("ultra.fixture","{}",False),0)
            local.assert_called_once_with("offline.call",{"id":"ultra.fixture","args":{},"mode":"plan"})
            bridge.assert_not_called()
if __name__=="__main__":unittest.main()
