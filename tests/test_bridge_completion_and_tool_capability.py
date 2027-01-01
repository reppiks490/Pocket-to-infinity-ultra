"""Refuse malformed adapter receipts and explicit malformed tool negotiation."""
import json,pathlib,subprocess,tempfile,types,unittest
from unittest.mock import patch
import pocket
class CompletionAndCapability(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name);self.app=self.root/'app';self.app.mkdir();(self.app/'MCPLaunch.py').write_text('# inert')
        self.reply=b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"ok":true}}}'
    def call(self,receipt):
        with patch.object(pocket,'APP',self.app),patch.object(pocket,'ROOT',self.root),patch.object(pocket,'bounded_bridge',return_value=receipt):return pocket.mcp_call('fixture',{})
    def test_bad_completion_without_redaction_refuses_before_parse(self):
        for p in (None,{},types.SimpleNamespace(returncode=0,stdout=self.reply),subprocess.CompletedProcess([],0,self.reply,b'synthetic stderr'),subprocess.CompletedProcess([],0,self.reply,None)):
            with self.subTest(receipt_type=type(p).__name__),patch.object(pocket,'strict_bridge_json',wraps=pocket.strict_bridge_json)as parse:
                with self.assertRaises(pocket.Refusal) as e:self.call(p)
                self.assertEqual(e.exception.code,'INVALID_RESPONSE');parse.assert_not_called()
    def frame(self,capabilities):
        init={'jsonrpc':'2.0','id':1,'result':{'protocolVersion':'2025-06-18','capabilities':capabilities}}
        return subprocess.CompletedProcess([],0,json.dumps(init).encode()+b'\n'+self.reply,b'')
    def test_explicit_malformed_tool_capability_cannot_certify(self):
        for tools in (None,False,[],{'listChanged':1},{'listChanged':'true'}):
            with self.subTest(tools=tools),self.assertRaises(pocket.Refusal) as e:self.call(self.frame({'tools':tools}))
            self.assertEqual(e.exception.code,'BRIDGE_FAILED')
    def test_well_typed_optional_and_legacy_metadata(self):
        for caps in ({},{'tools':{}},{'tools':{'listChanged':False}},{'tools':{'listChanged':True,'future':1}}):
            self.assertEqual(self.call(self.frame(caps)),{'ok':True})
        self.assertEqual(self.call(subprocess.CompletedProcess([],0,self.reply,b'')),{'ok':True})
