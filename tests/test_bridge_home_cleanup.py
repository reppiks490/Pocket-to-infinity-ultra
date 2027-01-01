"""Typed disposable-home lifecycle refusals, no native bridge invocation."""
import pathlib,subprocess,tempfile,unittest
from unittest.mock import patch,Mock
import pocket

class HomeCleanup(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=pathlib.Path(t.name);self.app=self.root/'app';self.app.mkdir();(self.app/'MCPLaunch.py').write_text('# inert')
        self.reply=subprocess.CompletedProcess([],0,b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"ok":true}}}',b'')
    def test_creation_fault_refuses_before_backend(self):
        for fault in (OSError('private fixture'),ValueError('private fixture')):
            with self.subTest(fault=type(fault)),patch.object(pocket,'APP',self.app),patch.object(pocket,'ROOT',self.root),patch.object(pocket.tempfile,'TemporaryDirectory',side_effect=fault),patch.object(pocket,'bounded_bridge') as bridge:
                with self.assertRaises(pocket.Refusal) as e:pocket.mcp_call('fixture',{})
                self.assertEqual(e.exception.code,'BRIDGE_UNAVAILABLE');bridge.assert_not_called();self.assertNotIn('private fixture',str(e.exception))
    def test_cleanup_fault_refuses_before_response_parse(self):
        for fault in (OSError('private fixture'),ValueError('private fixture')):
            home=tempfile.TemporaryDirectory(dir=self.root);self.addCleanup(home.cleanup)
            class FakeHome:
                name=home.name
                def __enter__(self):return self.name
                def __exit__(self,*a):self.cleanup()
                def cleanup(self):raise fault
            with self.subTest(fault=type(fault)),patch.object(pocket,'APP',self.app),patch.object(pocket,'ROOT',self.root),patch.object(pocket.tempfile,'TemporaryDirectory',return_value=FakeHome()),patch.object(pocket,'bounded_bridge',return_value=self.reply) as bridge,patch.object(pocket,'strict_bridge_json',wraps=pocket.strict_bridge_json) as parser:
                with self.assertRaises(pocket.Refusal) as e:pocket.mcp_call('fixture',{})
                self.assertEqual(e.exception.code,'BRIDGE_CLEANUP_UNVERIFIED');bridge.assert_called_once();parser.assert_not_called();self.assertNotIn('private fixture',str(e.exception))
    def test_backend_refusal_still_cleans_real_fixture_home(self):
        homes=[]
        def bridge(argv,cwd,env,data):homes.append(pathlib.Path(env['HOME']));raise pocket.Refusal('DEADLINE_EXCEEDED','fixture',124)
        with patch.object(pocket,'APP',self.app),patch.object(pocket,'ROOT',self.root),patch.object(pocket,'bounded_bridge',side_effect=bridge):
            with self.assertRaises(pocket.Refusal) as e:pocket.mcp_call('fixture',{})
        self.assertEqual(e.exception.code,'DEADLINE_EXCEEDED');self.assertEqual(len(homes),1);self.assertFalse(homes[0].exists())
    def test_silent_cleanup_without_removal_is_not_success(self):
        home=tempfile.TemporaryDirectory(dir=self.root);self.addCleanup(home.cleanup)
        no_cleanup=Mock(name='fixture_home');no_cleanup.name=home.name
        with patch.object(pocket,'APP',self.app),patch.object(pocket,'ROOT',self.root),patch.object(pocket.tempfile,'TemporaryDirectory',return_value=no_cleanup),patch.object(pocket,'bounded_bridge',return_value=self.reply),patch.object(pocket,'strict_bridge_json',wraps=pocket.strict_bridge_json) as parser:
            with self.assertRaises(pocket.Refusal) as e:pocket.mcp_call('fixture',{})
        self.assertEqual(e.exception.code,'BRIDGE_CLEANUP_UNVERIFIED');parser.assert_not_called();no_cleanup.cleanup.assert_called_once()
