"""An explicit mode in a recognized success receipt cannot contradict the request."""
import unittest
import test_bound_mode_receipt as f
class BoundModeEcho(unittest.TestCase):
    setUp=f.BoundModeReceipt.setUp
    call=f.BoundModeReceipt.call
    def test_recognized_success_wrong_or_malformed_mode_refused(self):
        for status,run,mode in (("PLANNED",False,"execute"),("SHAPE_CHECKED",False,True),("EXECUTED",True,"plan"),("EXECUTED",True,None),("EXECUTED",True,{"mode":"execute"})):
            with self.subTest(status=status,mode=mode):
                self.assertEqual(self.call({"status":status,"mode":mode},run),("BRIDGE_MODE_MISMATCH",None))
    def test_exact_mode_and_omitted_legacy_echo_preserved(self):
        for status,run,mode in (("PLANNED",False,"plan"),("SHAPE_CHECKED",False,"plan"),("EXECUTED",True,"execute")):
            payload={"status":status,"mode":mode}
            self.assertEqual(self.call(payload,run),(0,payload))
            payload={"status":status};self.assertEqual(self.call(payload,run),(0,payload))
    def test_unknown_data_label_does_not_get_new_semantics(self):
        payload={"status":"future-data-label","mode":{"payload":1}}
        self.assertEqual(self.call(payload,False),(0,payload))
