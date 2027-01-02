"""Strict generated TAR profile binds zero-filled per-member padding."""
import unittest
from delta_restore_fixture import _read_tar,RestoreRefusal
import test_delta_stream_closure as closure
from test_delta_stream_closure import tar,h

class MemberPadding(unittest.TestCase):
    def test_nonzero_member_padding_refuses_before_publish_on_either_side(self):
        base=tar([("base",b"a")]);delta=tar([("next",b"b")])
        bad_base=bytearray(base);bad_base[513]=1
        bad_delta=bytearray(delta);bad_delta[1023]=1
        check=closure.StreamClosure()
        for a,b in ((bytes(bad_base),delta),(base,bytes(bad_delta))):
            with self.subTest(which=a!=base):
                check.perform(a,b)
    def test_partial_member_padding_cannot_hide_bytes_between_members(self):
        a=tar([("first",b"x"),("second",b"y")])
        bad=bytearray(a);bad[900]=7
        with self.assertRaises(RestoreRefusal):_read_tar(bytes(bad),h(bytes(bad)))
    def test_ordinary_boundary_sizes(self):
        items=[("empty",b""),("one",b"x"),("full",b"a"*512),("fullplus",b"b"*513)]
        a=tar(items)
        self.assertEqual(_read_tar(a,h(a)),dict(items))
if __name__=="__main__":unittest.main()
