"""Adapter and cleanup exceptions do not certify failed transport open."""
import unittest,urllib.error
import test_sugra_status_attribution as fixture
class TransportAttribution(unittest.TestCase):
    call=fixture.StatusAttribution.call
    def test_transport_error_only_when_open_observed(self):
        for kind in (OSError,urllib.error.URLError):
            for stage in ("build","enter","read","exit"):
                with self.subTest(kind=kind,stage=stage):
                    self.assertEqual(self.call(stage,kind("synthetic")), (1,{"error_code":"INVALID_RESPONSE"}))
            self.assertEqual(self.call("open",kind("synthetic")),(1,{"error_code":"TRANSPORT_UNAVAILABLE"}))
    def test_positive_is_unchanged(self):
        self.assertEqual(self.call("none",None),(0,{"fixture":True}))
