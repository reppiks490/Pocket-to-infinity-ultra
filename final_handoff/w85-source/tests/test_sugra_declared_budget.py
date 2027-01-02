"""Declared transport size refusal before the fake adapter reads."""
import unittest
import test_sugra_response_framing as framing

class DeclaredBudget(unittest.TestCase):
    def test_oversized_declared_body_denied_before_adapter(self):
        fixture=framing.DeclaredLength()
        for n in (1_048_577,12_000_001,99_999_999_999_999_999_999):
            with self.subTest(n=n):
                self.assertEqual(fixture.call(lengths=(str(n),),before=n),
                                 (1,{"error_code":"RESPONSE_BODY_LIMIT"},0))
    def test_exact_declared_cap_and_lengthless_legacy(self):
        fixture=framing.DeclaredLength()
        self.assertEqual(fixture.call(lengths=("1048576",),before=1048576),
                         (0,{"fixture":True},1))
        self.assertEqual(fixture.call(lengths=(),before=None,after=None),
                         (0,{"fixture":True},1))
    def test_oversized_suppressed_error_still_no_adapter_output(self):
        fixture=framing.DeclaredLength()
        self.assertEqual(fixture.call(lengths=("1048577",),before=1048577,suppress=True),
                         (1,{"error_code":"INVALID_RESPONSE"},0))
