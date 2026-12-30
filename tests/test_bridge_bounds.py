import os,pathlib,sys,tempfile,time,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

@unittest.skipUnless(os.name=="posix","requires POSIX process groups and pipe selectors")
class BridgeBound(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=tmp.name
        self.env={"PATH":"/usr/bin:/bin","HOME":tmp.name,"TMPDIR":tmp.name}
    def run_fixture(self,code,data=b"",limit=1024,timeout=2):
        return pocket.bounded_bridge([sys.executable,"-I","-B","-c",code],self.root,self.env,data,timeout,limit)
    def test_input_and_output(self):
        data=b"x"*200000
        r=self.run_fixture("import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())",data,limit=300000)
        self.assertEqual(r.stdout,data)
        self.assertEqual(r.returncode,0)
    def test_stdout_overflow(self):
        with self.assertRaises(pocket.Refusal) as e:
            self.run_fixture("import sys; sys.stdout.write('x'*20000)")
        self.assertEqual(e.exception.code,"OUTPUT_LIMIT")
    def test_stderr_counts_toward_same_limit(self):
        with self.assertRaises(pocket.Refusal) as e:
            self.run_fixture("import sys; sys.stdout.write('x'*600);sys.stderr.write('y'*600)")
        self.assertEqual(e.exception.code,"OUTPUT_LIMIT")
    def test_timeout(self):
        with self.assertRaises(pocket.Refusal) as e:
            self.run_fixture("import time; time.sleep(10)",timeout=.1)
        self.assertEqual(e.exception.code,"DEADLINE_EXCEEDED")
    def test_nonzero_exit_and_stderr_not_propagated(self):
        r=self.run_fixture("import sys;sys.stderr.write('private fixture');sys.exit(7)")
        self.assertEqual(r.returncode,7)
        self.assertEqual(r.stderr,b"")
    def test_child_closes_stdin(self):
        # A valid-looking reply cannot certify a request that was never fully
        # delivered even to the child pipe.
        with self.assertRaises(pocket.Refusal) as err:
            self.run_fixture("import os,sys;os.close(0);sys.stdout.write('ok')",b"x"*200000)
        self.assertEqual(err.exception.code,"BRIDGE_INPUT_INCOMPLETE")
    def test_descendant_holding_pipes_stops_on_timeout(self):
        marker=pathlib.Path(self.root)/"late-marker"
        child="import time,pathlib; time.sleep(.4); pathlib.Path('late-marker').write_text('late')"
        script="import subprocess,sys;subprocess.Popen([sys.executable,'-I','-B','-c',"+repr(child)+"])" 
        with self.assertRaises(pocket.Refusal) as e:
            self.run_fixture(script,timeout=.1)
        self.assertEqual(e.exception.code,"DEADLINE_EXCEEDED")
        time.sleep(.5)
        self.assertFalse(marker.exists())

    def test_launch_failure_is_a_typed_refusal(self):
        with self.assertRaises(pocket.Refusal) as err:
            pocket.bounded_bridge([str(pathlib.Path(self.root)/"missing-fixture")],self.root,self.env,b"")
        self.assertEqual(err.exception.code,"BRIDGE_UNAVAILABLE")
        self.assertNotIn(self.root,str(err.exception))

    def test_clean_parent_exit_cleans_descendant_without_inherited_pipes(self):
        marker=pathlib.Path(self.root)/"late-success-marker"
        child="import time,pathlib; time.sleep(.3); pathlib.Path('late-success-marker').write_text('late')"
        script=("import subprocess,sys; subprocess.Popen([sys.executable,'-I','-B','-c',"+repr(child)+"],"
                "stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);print('ok')")
        r=self.run_fixture(script)
        self.assertEqual(r.returncode,0)
        self.assertEqual(r.stdout,b"ok\n")
        time.sleep(.4)
        self.assertFalse(marker.exists())

    def test_selector_setup_failure_never_starts_child(self):
        from unittest.mock import patch
        with patch.object(pocket.selectors,"DefaultSelector",side_effect=OSError("fixture")),patch.object(pocket.subprocess,"Popen") as spawn:
            with self.assertRaises(pocket.Refusal) as err:self.run_fixture("print('fixture')")
            self.assertEqual(err.exception.code,"BRIDGE_UNAVAILABLE")
            spawn.assert_not_called()

    def test_invalid_direct_bridge_bounds_or_payload_refuse_before_spawn(self):
        from unittest.mock import patch
        for data,timeout,limit in [(b"",True,1024),(b"","1",1024),(b"",1,True),(b"",1,1.5),("text",1,1024)]:
            with self.subTest(data_type=type(data),timeout=timeout,limit=limit),patch.object(pocket.subprocess,"Popen") as spawn,patch.object(pocket.os,"killpg"):
                with self.assertRaises(pocket.Refusal) as err:
                    self.run_fixture("print('fixture')",data=data,limit=limit,timeout=timeout)
                self.assertEqual(err.exception.code,"INPUT_INVALID")
                spawn.assert_not_called()

    def fake_reply(self,stdout):
        from unittest.mock import patch
        app=pathlib.Path(self.root)/"app";app.mkdir(exist_ok=True)
        (app/"MCPLaunch.py").write_text("# inert fixture")
        import subprocess
        with patch.object(pocket,"APP",app),patch.object(pocket,"ROOT",pathlib.Path(self.root)),patch.object(pocket,"bounded_bridge",return_value=subprocess.CompletedProcess([],0,stdout,b"")):
            return pocket.mcp_call("fixture",{})

    def test_ambiguous_duplicate_reply_keys(self):
        reply=b'{"jsonrpc":"2.0","id":1,"id":2,"result":{"structuredContent":{"ok":true}}}'
        with self.assertRaises(pocket.Refusal) as err:self.fake_reply(reply)
        self.assertEqual(err.exception.code,"INVALID_RESPONSE")

    def test_duplicate_keys_in_legacy_text_receipt(self):
        import json
        reply=json.dumps({"jsonrpc":"2.0","id":2,"result":{"content":[{"text":'{"ok":false,"ok":true}'}]}}).encode()
        with self.assertRaises(pocket.Refusal) as err:self.fake_reply(reply)
        self.assertEqual(err.exception.code,"INVALID_RESPONSE")

    def test_unique_reply_preserved(self):
        reply=b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"ok":true}}}'
        self.assertEqual(self.fake_reply(reply),{"ok":True})

    def test_nonfinite_reply_refused(self):
        reply=b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"value":NaN}}}'
        with self.assertRaises(pocket.Refusal) as err:self.fake_reply(reply)
        self.assertEqual(err.exception.code,"INVALID_RESPONSE")

    def test_structured_array_receipt_preserved(self):
        reply=b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":[{"ok":true}]}}'
        self.assertEqual(self.fake_reply(reply),[{"ok":True}])

    def test_ambiguous_legacy_content_refused(self):
        import json
        reply=json.dumps({"jsonrpc":"2.0","id":2,"result":{"content":[{"text":'{"ok":true}'},{"text":'{"ok":false}'}]}}).encode()
        with self.assertRaises(pocket.Refusal) as err:self.fake_reply(reply)
        self.assertEqual(err.exception.code,"INVALID_RESPONSE")

    def test_non_boolean_error_state_refused(self):
        reply=b'{"jsonrpc":"2.0","id":2,"result":{"isError":0,"structuredContent":{"ok":true}}}'
        with self.assertRaises(pocket.Refusal) as err:self.fake_reply(reply)
        self.assertEqual(err.exception.code,"INVALID_RESPONSE")

    def test_single_legacy_content_still_supported(self):
        reply=b'{"jsonrpc":"2.0","id":2,"result":{"isError":false,"content":[{"text":"{\\"ok\\":true}"}]}}'
        self.assertEqual(self.fake_reply(reply),{"ok":True})

    def test_mixed_malformed_stdout_cannot_certify_valid_reply(self):
        valid=b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"ok":true}}}'
        for malformed in (b'not json',b'{"log":"not a protocol frame"}',b'[]'):
            with self.subTest(frame=malformed):
                with self.assertRaises(pocket.Refusal) as err:self.fake_reply(malformed+b"\n"+valid)
                self.assertEqual(err.exception.code,"INVALID_RESPONSE")
        self.assertEqual(self.fake_reply(b"\n"+valid+b"\n"),{"ok":True})

    def test_explicit_initialization_failure_cannot_certify_call(self):
        valid=b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"ok":true}}}'
        error=b'{"jsonrpc":"2.0","id":1,"error":{"code":-32603,"message":"failure"}}'
        with self.assertRaises(pocket.Refusal):self.fake_reply(error+b"\n"+valid)

    def test_fractional_response_id_cannot_match_integer_request(self):
        with self.assertRaises(pocket.Refusal):
            self.fake_reply(b'{"jsonrpc":"2.0","id":2.0,"result":{"structuredContent":{"ok":true}}}')

    def test_legacy_absent_initialize_and_explicit_success_supported(self):
        valid=b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"ok":true}}}'
        initialized=b'{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-06-18"}}'
        self.assertEqual(self.fake_reply(initialized+b"\n"+valid),{"ok":True})
        self.assertEqual(self.fake_reply(valid),{"ok":True})
        with self.assertRaises(pocket.Refusal):self.fake_reply(initialized+b"\n"+initialized+b"\n"+valid)

    def test_nonfinite_or_unserializable_request_refused_before_process(self):
        from unittest.mock import patch
        app=pathlib.Path(self.root)/"app";app.mkdir()
        (app/"MCPLaunch.py").write_text("# inert fixture")
        for value in (float("nan"),object(),float("inf")):
            with self.subTest(value=type(value).__name__),patch.object(pocket,"APP",app),patch.object(pocket,"bounded_bridge") as runner:
                with self.assertRaises(pocket.Refusal) as err:
                    pocket.mcp_call("fixture",{"value":value})
                self.assertEqual(err.exception.code,"INPUT_INVALID")
                runner.assert_not_called()

    def test_non_utf8_reply_refused(self):
        reply='{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"ok":true}}}'
        for encoding in ("utf-16","utf-32"):
            with self.subTest(encoding=encoding),self.assertRaises(pocket.Refusal) as err:
                self.fake_reply(reply.encode(encoding))
            self.assertEqual(err.exception.code,"INVALID_RESPONSE")
        self.assertEqual(self.fake_reply(reply.encode("utf-8")),{"ok":True})

    def test_conflicting_json_content_cannot_certify_structured_receipt(self):
        import json
        def reply(text):
            return json.dumps({"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"ok":True},"content":[{"type":"text","text":text}]}}).encode()
        for content in ('{"ok":false}','{"ok":1}','{"ok":true,"ok":false}'):
            with self.subTest(content=content):
                with self.assertRaises(pocket.Refusal) as err:
                    self.fake_reply(reply(content))
                self.assertEqual(err.exception.code,"INVALID_RESPONSE")
        self.assertEqual(self.fake_reply(reply('{"ok":true}')),{"ok":True})
        self.assertEqual(self.fake_reply(reply('Human-readable summary')),{"ok":True})

    def test_extreme_direct_bounds_refuse_without_selector_or_child(self):
        from unittest.mock import patch
        # Do not render giant numbers or data in test output.
        for data,timeout,limit in ((b"",10**400,1024),(b"",901,1024),
                                  (b"",1,pocket.core.LIMIT+1),(b"x"*(pocket.core.LIMIT+1),1,1024)):
            with patch.object(pocket.selectors,"DefaultSelector") as selector,patch.object(pocket.subprocess,"Popen") as spawn,patch.object(pocket.os,"killpg"):
                with self.assertRaises(pocket.Refusal) as err:
                    self.run_fixture("print('fixture')",data=data,timeout=timeout,limit=limit)
                self.assertEqual(err.exception.code,"INPUT_INVALID")
                selector.assert_not_called();spawn.assert_not_called()
        self.assertEqual(self.run_fixture("print('ok')",timeout=900,limit=pocket.core.LIMIT).stdout,b"ok\n")

    def test_request_json_does_not_coerce_keys_or_non_json_containers(self):
        from unittest.mock import patch
        from subprocess import CompletedProcess
        app=pathlib.Path(self.root)/"app";app.mkdir()
        (app/"MCPLaunch.py").write_text("# inert fixture")
        reply=b'{"jsonrpc":"2.0","id":2,"result":{"structuredContent":{"ok":true}}}'
        cycle=[];cycle.append(cycle)
        for value in ({1:"number","1":"text"},{True:"boolean"}, {"nested":{"x":(1,2)}},{"cycle":cycle}):
            with patch.object(pocket,"APP",app),patch.object(pocket,"ROOT",pathlib.Path(self.root)),patch.object(pocket,"bounded_bridge",return_value=CompletedProcess([],0,reply,b"")) as runner:
                with self.assertRaises(pocket.Refusal) as err:pocket.mcp_call("fixture",value)
                self.assertEqual(err.exception.code,"INPUT_INVALID")
                runner.assert_not_called()
        with patch.object(pocket,"APP",app),patch.object(pocket,"ROOT",pathlib.Path(self.root)),patch.object(pocket,"bounded_bridge",return_value=CompletedProcess([],0,reply,b"")) as runner:
            self.assertEqual(pocket.mcp_call("fixture",{"1":[True,1,None]}),{"ok":True})
            runner.assert_called_once()

    def test_bridge_json_requires_valid_unicode_scalar_keys_and_values(self):
        import json
        from unittest.mock import patch
        from subprocess import CompletedProcess
        app=pathlib.Path(self.root)/"app";app.mkdir(exist_ok=True)
        (app/"MCPLaunch.py").write_text("# inert fixture")
        def frame(value):
            return json.dumps({"jsonrpc":"2.0","id":2,"result":{"structuredContent":value}}).encode()
        for value in ({"text":chr(0xd800)},{chr(0xdfff):"fixture"},{"nested":[chr(0xd800)]}):
            with self.subTest(type=list(value.keys())[0].isascii()):
                with self.assertRaises(pocket.Refusal) as err:self.fake_reply(frame(value))
                self.assertEqual(err.exception.code,"INVALID_RESPONSE")
                with patch.object(pocket,"APP",app),patch.object(pocket,"ROOT",pathlib.Path(self.root)),patch.object(pocket,"bounded_bridge",return_value=CompletedProcess([],0,frame({"ok":True}),b"")) as runner:
                    with self.assertRaises(pocket.Refusal) as err:pocket.mcp_call("fixture",value)
                    self.assertEqual(err.exception.code,"INPUT_INVALID")
                    runner.assert_not_called()
        self.assertEqual(self.fake_reply(frame({"text":"é😀"})),{"text":"é😀"})
