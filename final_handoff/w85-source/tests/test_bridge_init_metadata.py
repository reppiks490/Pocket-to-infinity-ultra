"""Supplied initialization metadata must be typed; absent fields stay legacy."""
import unittest
import test_bridge_negotiation as f
import pocket
class InitMetadata(unittest.TestCase):
    setUp=f.ExplicitNegotiation.setUp
    call=f.ExplicitNegotiation.call
    def test_malformed_optional_explicit_fields_cannot_certify(self):
        for extra in ({'capabilities':[]},{'capabilities':None},{'serverInfo':True},{'serverInfo':{}},{'serverInfo':{'name':'fixture','version':False}},{'serverInfo':{'name':'','version':'1'}},{'serverInfo':{'name':'fixture\n','version':'1'}},{'instructions':[]},{'instructions':None}):
            with self.subTest(extra=extra):
                with self.assertRaises(pocket.Refusal) as e:self.call([f.frame(1,{'protocolVersion':'2025-06-18',**extra}),self.result])
                self.assertEqual(e.exception.code,'BRIDGE_FAILED')
    def test_complete_explicit_and_known_legacy(self):
        self.assertEqual(self.call([f.frame(1,{'protocolVersion':'2025-06-18','capabilities':{'tools':{}},'serverInfo':{'name':'fixture','version':'1.0','extra':True},'instructions':'line 1\nline 2'}),self.result]),{'ok':True})
        self.assertEqual(self.call([self.init,self.result]),{'ok':True})
        self.assertEqual(self.call([self.result]),{'ok':True})
