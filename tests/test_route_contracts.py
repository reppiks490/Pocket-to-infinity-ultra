from contextlib import closing
import contextlib,io,json,pathlib,sqlite3,tempfile,types,unittest,sys
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket,activation

class RouteContracts(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db=pathlib.Path(tmp.name)/"catalog.sqlite"
        c=sqlite3.connect(self.db)
        try:
            c.executescript("""CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT);
            CREATE TABLE invoke_registry(idx INTEGER,kind TEXT,name TEXT,invoke_status TEXT,installed_path TEXT,blocker TEXT,entrypoint TEXT);
            INSERT INTO records VALUES(1,'remote','bound.fixture');
            INSERT INTO invoke_registry VALUES
            (2,'remote','fixture-denied','invocable_now','','',''),
            (3,'remote','fixture-ok','invocable_now','','',''),
            (4,'remote','fixture-host','invocable_now_muse_native_or_connected','','',''),
            (5,'remote','fixture-blocked','quarantined','','',''),
            (6,'remote','fixture-path','invocable_now','deny-marker','',''),
            (7,'remote','fixture-entrypoint','invocable_now','','','deny-marker'),
            (NULL,'remote','fixture-no-id','invocable_now','','','');
            INSERT INTO records SELECT idx,kind,name FROM invoke_registry WHERE idx IS NOT NULL;""")
            c.commit()
        finally:
            c.close()
    def args(self,extra):
        return types.SimpleNamespace(id="1",arguments=None,run=False,extra=extra,timeout=300)
    def test_unsupported_bound_extra_refused_before_dispatch(self):
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"bound") as bound:
            with self.assertRaises(pocket.Refusal) as e:
                pocket.run_ref(self.args(["--unknown-flag"]))
            self.assertEqual(e.exception.code,"INPUT_INVALID")
            bound.assert_not_called()
    def test_bound_plan_without_extra_preserved(self):
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"bound",return_value=0) as bound:
            self.assertEqual(pocket.run_ref(self.args([])),0)
            bound.assert_called_once_with("bound.fixture",None,False,"remote",expected_idx=1)
    def test_invocable_discovery_matches_policy_and_limit(self):
        a=types.SimpleNamespace(cmd="routes-list",kind="remote",invocable=True,limit=2)
        with patch.object(activation,"DENIED",{"fixture-denied","deny-marker"}),patch.object(pocket,"DB",self.db),patch.object(pocket,"parse",return_value=a),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pocket.main(),0)
        rows=json.loads(out.getvalue())
        self.assertEqual([r["idx"] for r in rows],[3,4])
    def test_full_invocable_list_excludes_path_and_entrypoint_policy(self):
        a=types.SimpleNamespace(cmd="routes-list",kind="remote",invocable=True,limit=20)
        with patch.object(activation,"DENIED",{"fixture-denied","deny-marker"}),patch.object(pocket,"DB",self.db),patch.object(pocket,"parse",return_value=a),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pocket.main(),0)
        self.assertEqual([r["idx"] for r in json.loads(out.getvalue())],[3,4])

    def test_numeric_fallback_binds_integer_without_column_affinity(self):
        c=sqlite3.connect(self.db)
        try:
            c.executescript("DROP TABLE records; CREATE TABLE records(idx,kind,name); INSERT INTO records VALUES(1,'remote','bound.fixture');")
            c.commit()
        finally:
            c.close()
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"bound",return_value=0) as bound:
            self.assertEqual(pocket.run_ref(self.args([])),0)
            bound.assert_called_once_with("bound.fixture",None,False,"remote",expected_idx=1)

    def test_non_ascii_decimal_refused_before_lookup(self):
        a=self.args([]);a.id="\u0661"
        with patch.object(pocket,"rows") as rows,patch.object(pocket,"bound") as bound:
            with self.assertRaises(pocket.Refusal) as err:
                pocket.run_ref(a)
            self.assertEqual(err.exception.code,"INVALID_ID")
            rows.assert_not_called()
            bound.assert_not_called()

    def test_invalid_named_registry_id_never_dispatches(self):
        c=sqlite3.connect(self.db)
        try:
            c.execute("INSERT INTO invoke_registry VALUES(NULL,'remote','bad-id','invocable_now','','','')")
            c.commit()
        finally:
            c.close()
        a=self.args([]);a.id="bad-id";a.run=True
        with patch.object(pocket,"DB",self.db),patch.object(activation,"smoke") as smoke,patch.object(pocket,"bound") as bound:
            with self.assertRaises(pocket.Refusal) as err:
                pocket.run_ref(a)
            self.assertEqual(err.exception.code,"INVALID_ID")
            smoke.assert_not_called()
            bound.assert_not_called()

    def test_invalid_fallback_id_never_dispatches(self):
        c=sqlite3.connect(self.db)
        try:
            c.execute("INSERT INTO records VALUES(NULL,'remote','bad-bound')")
            c.commit()
        finally:
            c.close()
        a=self.args([]);a.id="bad-bound";a.run=True
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"bound") as bound:
            with self.assertRaises(pocket.Refusal) as err:
                pocket.run_ref(a)
            self.assertEqual(err.exception.code,"INVALID_ID")
            bound.assert_not_called()

    def test_exact_named_route_even_under_nocase_schema(self):
        with closing(sqlite3.connect(self.db)) as c, c:
            c.executescript("DROP TABLE records;"
                            "CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT COLLATE NOCASE);"
                            "INSERT INTO records VALUES(1,'remote','bound.fixture');")
        a=self.args([]); a.id="BOUND.FIXTURE"
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"bound") as bound:
            with self.assertRaises(pocket.Refusal) as err: pocket.run_ref(a)
            self.assertEqual(err.exception.code,"NOT_FOUND")
            bound.assert_not_called()

    def test_direct_bound_invalid_catalog_id_refused_before_bridge(self):
        with closing(sqlite3.connect(self.db)) as c, c:
            c.execute("INSERT INTO records VALUES(NULL,'remote','bad.bound')")
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call") as bridge:
            with self.assertRaises(pocket.Refusal) as err: pocket.bound("bad.bound",None,True)
            self.assertEqual(err.exception.code,"INVALID_ID")
            bridge.assert_not_called()

    def test_direct_bound_quarantined_registry_row_refused(self):
        with closing(sqlite3.connect(self.db)) as c, c:
            c.execute("INSERT INTO invoke_registry VALUES(1,'remote','bound.fixture','quarantined','','','')")
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call") as bridge:
            with self.assertRaises(pocket.Refusal) as err: pocket.bound("bound.fixture",None,True)
            self.assertEqual(err.exception.code,"POLICY_BLOCKED")
            bridge.assert_not_called()

    def test_direct_bound_denied_marker_refused(self):
        with closing(sqlite3.connect(self.db)) as c, c:
            c.execute("INSERT INTO records VALUES(12,'remote','denied.fixture')")
        with patch.object(activation,"DENIED",{"denied"}),patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call") as bridge:
            with self.assertRaises(pocket.Refusal) as err: pocket.bound("denied.fixture",None,True)
            self.assertEqual(err.exception.code,"POLICY_BLOCKED")
            bridge.assert_not_called()

    def test_bound_conflicting_registry_identity_refused(self):
        for row in ((1,'remote','other.name'),(9,'remote','bound.fixture'),(1,'local','bound.fixture')):
            with self.subTest(row=row),closing(sqlite3.connect(self.db)) as c,c:
                c.execute("DELETE FROM invoke_registry WHERE idx=1 OR idx=9")
                c.execute("INSERT INTO invoke_registry VALUES(?,?,?,'public_api_no_key','','','')",row)
                c.commit()
                with patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge:
                    with self.assertRaises(pocket.Refusal) as err: pocket.bound("bound.fixture",None,False)
                    self.assertEqual(err.exception.code,"IDENTITY_CONFLICT")
                    bridge.assert_not_called()

    def test_bound_matching_registry_identity_preserves_plan(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("INSERT INTO invoke_registry VALUES(1,'remote','bound.fixture','public_api_no_key','','','')")
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(pocket.bound("bound.fixture",None,False),0)
            bridge.assert_called_once_with("pocket_execute",{"route":"bound.fixture","arguments":{},"mode":"plan"})

    def test_ambiguous_invoke_never_inspects_or_smokes(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("INSERT INTO invoke_registry VALUES(21,'remote','fixture-ok','invocable_now','','','')")
        a=self.args([]);a.id="fixture-ok";a.run=True
        with patch.object(pocket,"DB",self.db),patch.object(activation,"inspect") as inspect,patch.object(activation,"smoke") as smoke,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(pocket.run_ref(a),2)
            inspect.assert_not_called()
            smoke.assert_not_called()

    def test_duplicate_matching_registry_rows_refused(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executemany("INSERT INTO invoke_registry VALUES(1,'remote','bound.fixture','public_api_no_key','','','')",[(),()])
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call") as bridge:
            with self.assertRaises(pocket.Refusal) as err: pocket.bound("bound.fixture",None,False)
            self.assertEqual(err.exception.code,"IDENTITY_CONFLICT")
            bridge.assert_not_called()

    def test_nonadmitted_registry_status_never_dispatches(self):
        for status in ("metadata_only","blocked_on_connect","QUARANTINED","unrecognized",None,12):
            with self.subTest(status=status),closing(sqlite3.connect(self.db)) as c,c:
                c.execute("DELETE FROM invoke_registry WHERE idx=1")
                c.execute("INSERT INTO invoke_registry VALUES(1,'remote','bound.fixture',?,'','','')",(status,))
                c.commit()
                with patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge:
                    with self.assertRaises(pocket.Refusal) as err: pocket.bound("bound.fixture",None,False)
                    self.assertEqual(err.exception.code,"ROUTE_NOT_ADMITTED")
                    bridge.assert_not_called()

    def test_active_registry_identity_conflict_refused_before_inspection(self):
        for record in (None,(3,'remote','other'),(3,'local','fixture-ok')):
            with self.subTest(record=record),closing(sqlite3.connect(self.db)) as c,c:
                c.execute("DELETE FROM records WHERE idx=3")
                if record:c.execute("INSERT INTO records VALUES(?,?,?)",record)
                c.commit()
                a=self.args([]);a.id="3";a.run=True
                with patch.object(pocket,"DB",self.db),patch.object(activation,"inspect",return_value={"dir":"fixture"}) as inspect,patch.object(activation,"smoke",return_value={"exit_code":0}) as smoke,contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaises(pocket.Refusal) as err:pocket.run_ref(a)
                    self.assertEqual(err.exception.code,"IDENTITY_CONFLICT")
                    inspect.assert_not_called();smoke.assert_not_called()

    def test_matching_active_registry_identity_still_inspects(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("DELETE FROM records WHERE idx=3")
            c.execute("INSERT INTO records VALUES(3,'remote','fixture-ok')")
        a=self.args([]);a.id="3";a.run=True
        with patch.object(pocket,"DB",self.db),patch.object(activation,"inspect",return_value={"dir":"fixture"}) as inspect,patch.object(activation,"smoke",return_value={"exit_code":0}) as smoke,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(pocket.run_ref(a),0)
            inspect.assert_called_once();smoke.assert_called_once()


    def test_bound_duplicate_base_id_refused_without_bridge(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("INSERT INTO records VALUES(1,'skill','conflicting record')")
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge:
            with self.assertRaises(pocket.Refusal) as err:pocket.bound("bound.fixture",None,False)
            self.assertEqual(err.exception.code,"IDENTITY_CONFLICT")
            bridge.assert_not_called()

    def test_route_discovery_excludes_conflicts_before_limit(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("DELETE FROM records WHERE idx=3")
            c.execute("INSERT INTO invoke_registry VALUES(8,'remote','valid-after-conflict','public_api_no_key','','','')")
            c.execute("INSERT INTO records VALUES(8,'remote','valid-after-conflict')")
        a=types.SimpleNamespace(cmd="routes-list",kind="remote",invocable=True,limit=2)
        with patch.object(activation,"DENIED",{"fixture-denied","deny-marker"}),patch.object(pocket,"DB",self.db),patch.object(pocket,"parse",return_value=a),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pocket.main(),0)
        self.assertEqual([r["idx"] for r in json.loads(out.getvalue())],[4,8])

    def test_numeric_fallback_refuses_reassigned_identity(self):
        actual=pocket.bound
        def reassigned(*args,**kwargs):
            with closing(sqlite3.connect(self.db)) as c,c:
                c.execute("UPDATE records SET idx=99 WHERE idx=1")
            return actual(*args,**kwargs)
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"bound",side_effect=reassigned),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(pocket.Refusal) as err:pocket.run_ref(self.args([]))
            self.assertEqual(err.exception.code,"IDENTITY_CONFLICT")
            bridge.assert_not_called()

    def test_catalog_id_cannot_redirect_to_offline_namespace(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("UPDATE records SET name='ultra.synthetic' WHERE idx=1")
        with patch.object(pocket,"DB",self.db),patch.object(pocket.core,"local") as local:
            with self.assertRaises(pocket.Refusal) as err:pocket.run_ref(self.args([]))
            self.assertEqual(err.exception.code,"IDENTITY_CONFLICT")
            local.assert_not_called()

    def test_bound_catalog_identity_and_registry_use_one_query(self):
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"rows",wraps=pocket.rows) as rows,patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(pocket.bound("bound.fixture",None,False),0)
            rows.assert_called_once()
            bridge.assert_called_once()

    def test_matching_but_malformed_active_identity_refuses_before_inspection(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("UPDATE records SET name='fixture'||char(0)||'suffix' WHERE idx=3")
            c.execute("UPDATE invoke_registry SET name='fixture'||char(0)||'suffix' WHERE idx=3")
        a=self.args([]);a.id="3";a.run=True
        with patch.object(pocket,"DB",self.db),patch.object(activation,"inspect",return_value={"dir":"fixture"}) as inspect,patch.object(activation,"smoke",return_value={"exit_code":0}) as smoke,contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(pocket.Refusal) as err:pocket.run_ref(a)
            self.assertEqual(err.exception.code,"IDENTITY_CONFLICT")
            inspect.assert_not_called();smoke.assert_not_called()

    def test_control_in_direct_route_refused_before_bridge(self):
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call") as bridge:
            with self.assertRaises(pocket.Refusal) as err:pocket.bound("bound.fixture\x00suffix",None,True)
            self.assertEqual(err.exception.code,"INPUT_INVALID")
            bridge.assert_not_called()

    def test_invocable_discovery_masks_malformed_exact_pair(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("UPDATE records SET name='fixture'||char(0)||'suffix' WHERE idx=3")
            c.execute("UPDATE invoke_registry SET name='fixture'||char(0)||'suffix' WHERE idx=3")
        a=types.SimpleNamespace(cmd="routes-list",kind="remote",invocable=True,limit=20)
        with patch.object(activation,"DENIED",{"fixture-denied","deny-marker"}),patch.object(pocket,"DB",self.db),patch.object(pocket,"parse",return_value=a),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pocket.main(),0)
        self.assertEqual([r["idx"] for r in json.loads(out.getvalue())],[4])

    def test_nontext_active_metadata_refused_before_smoke(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("UPDATE invoke_registry SET entrypoint=x'7b7d' WHERE idx=3")
        a=self.args([]);a.id="3";a.run=True
        with patch.object(pocket,"DB",self.db),patch.object(activation,"inspect",return_value={"dir":"fixture"}) as inspect,patch.object(activation,"smoke",return_value={"exit_code":0}) as smoke,contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(pocket.Refusal) as err:pocket.run_ref(a)
            self.assertEqual(err.exception.code,"IDENTITY_CONFLICT")
            inspect.assert_not_called();smoke.assert_not_called()

    def test_nontext_bound_metadata_refused_before_bridge(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("INSERT INTO invoke_registry VALUES(1,'remote','bound.fixture','public_api_no_key',x'00FF','','')")
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaises(pocket.Refusal) as err:pocket.bound("bound.fixture",None,False)
            self.assertEqual(err.exception.code,"IDENTITY_CONFLICT")
            bridge.assert_not_called()

    def test_invocable_discovery_omits_binary_route_metadata_before_limit(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("UPDATE invoke_registry SET installed_path=x'00FF' WHERE idx=3")
        a=types.SimpleNamespace(cmd="routes-list",kind="remote",invocable=True,limit=1)
        with patch.object(activation,"DENIED",{"fixture-denied","deny-marker"}),patch.object(pocket,"DB",self.db),patch.object(pocket,"parse",return_value=a),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pocket.main(),0)
        self.assertEqual([r["idx"] for r in json.loads(out.getvalue())],[4])

    def test_invalid_active_smoke_arguments_refuse_before_inspection(self):
        a=self.args([]);a.id="3";a.run=True;a.arguments="{}"
        with patch.object(pocket,"DB",self.db),patch.object(activation,"inspect",return_value={"dir":"fixture"}) as inspect,patch.object(activation,"smoke") as smoke:
            with self.assertRaises(pocket.Refusal) as err:pocket.run_ref(a)
            self.assertEqual(err.exception.code,"INPUT_INVALID")
            inspect.assert_not_called();smoke.assert_not_called()

    def test_invalid_direct_smoke_timeout_refuses_before_inspection(self):
        a=self.args([]);a.id="3";a.run=True;a.timeout=float("nan")
        with patch.object(pocket,"DB",self.db),patch.object(activation,"inspect",return_value={"dir":"fixture"}) as inspect,patch.object(activation,"smoke") as smoke:
            with self.assertRaises(pocket.Refusal) as err:pocket.run_ref(a)
            self.assertEqual(err.exception.code,"TIMEOUT_INVALID")
            inspect.assert_not_called();smoke.assert_not_called()

    def test_disallowed_smoke_flags_refuse_before_path_or_process_boundary(self):
        for extra in (["--arbitrary"],["--help","--version","-v"]):
            a=self.args(extra);a.id="3";a.run=True
            with self.subTest(extra=extra),patch.object(pocket,"DB",self.db),patch.object(activation,"inspect",return_value={"dir":"fixture"}) as inspect,patch.object(activation,"smoke",return_value={"exit_code":3}) as smoke,contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(pocket.Refusal) as err:pocket.run_ref(a)
                self.assertEqual(err.exception.code,"INPUT_INVALID")
                inspect.assert_not_called();smoke.assert_not_called()

    def test_allowed_smoke_flags_preserved_at_mock_boundary(self):
        a=self.args(["--help"]);a.id="3";a.run=True
        with patch.object(pocket,"DB",self.db),patch.object(activation,"inspect",return_value={"dir":"fixture"}) as inspect,patch.object(activation,"smoke",return_value={"exit_code":0}) as smoke,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(pocket.run_ref(a),0)
            smoke.assert_called_once_with({"dir":"fixture"},300,["--help"])

    def test_invalid_utf8_active_route_refuses_before_inspection(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("UPDATE invoke_registry SET entrypoint=CAST(x'FF' AS TEXT) WHERE idx=3")
        a=self.args([]);a.id="3";a.run=True
        with patch.object(pocket,"DB",self.db),patch.object(activation,"inspect") as inspect,patch.object(activation,"smoke") as smoke:
            with self.assertRaises(pocket.Refusal) as err:pocket.run_ref(a)
            self.assertEqual(err.exception.code,"CATALOG_QUERY_FAILED")
            inspect.assert_not_called();smoke.assert_not_called()

    def test_failed_bound_catalog_read_cannot_fallback_to_bridge(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("INSERT INTO invoke_registry VALUES(1,'remote','bound.fixture','public_api_no_key',CAST(x'FF' AS TEXT),'','')")
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call") as bridge:
            with self.assertRaises(pocket.Refusal) as err:pocket.bound("bound.fixture",None,False)
            self.assertEqual(err.exception.code,"CATALOG_QUERY_FAILED")
            bridge.assert_not_called()

    def test_nonregular_catalog_never_falls_back_to_standalone_bridge(self):
        app=self.db.parent/"app";app.mkdir()
        (app/"MCPLaunch.py").write_text("# inert fixture")
        directory=self.db.parent/"invalid-catalog";directory.mkdir()
        dangling=self.db.parent/"dangling-catalog";dangling.symlink_to(self.db.parent/"missing")
        for path in (directory,dangling):
            with self.subTest(path=path.name),patch.object(pocket,"DB",path),patch.object(pocket,"APP",app),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(pocket.Refusal) as err:pocket.bound("bound.fixture",None,False)
                self.assertEqual(err.exception.code,"CATALOG_UNAVAILABLE")
                bridge.assert_not_called()
        with patch.object(pocket,"DB",self.db.parent/"absent"),patch.object(pocket,"APP",app),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(pocket.bound("bound.fixture",None,False),0)
            bridge.assert_called_once()

    def test_nonboolean_execution_mode_refused_at_direct_bound_interface(self):
        for flag in ("false",1,None):
            with self.subTest(flag=flag),patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(pocket.Refusal) as err:pocket.bound("bound.fixture",None,flag)
                self.assertEqual(err.exception.code,"INPUT_INVALID")
                bridge.assert_not_called()

    def test_nonboolean_execution_mode_refused_before_registry_lookup(self):
        a=self.args([]);a.id="3";a.run="false"
        with patch.object(pocket,"rows") as rows,patch.object(activation,"inspect") as inspect,patch.object(activation,"smoke") as smoke:
            with self.assertRaises(pocket.Refusal) as err:pocket.run_ref(a)
            self.assertEqual(err.exception.code,"INPUT_INVALID")
            rows.assert_not_called();inspect.assert_not_called();smoke.assert_not_called()

    def test_control_in_route_path_refuses_before_inspection_or_bound_bridge(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("UPDATE invoke_registry SET installed_path='prefix'||char(0)||'suffix' WHERE idx=3")
            c.execute("INSERT INTO invoke_registry VALUES(1,'remote','bound.fixture','public_api_no_key','path'||char(10),'','')")
        a=self.args([]);a.id="3";a.run=True
        with patch.object(pocket,"DB",self.db),patch.object(activation,"inspect") as inspect,patch.object(activation,"smoke") as smoke,patch.object(pocket,"mcp_call") as bridge:
            with self.assertRaises(pocket.Refusal) as err:pocket.run_ref(a)
            self.assertEqual(err.exception.code,"IDENTITY_CONFLICT")
            with self.assertRaises(pocket.Refusal) as err:pocket.bound("bound.fixture",None,False)
            self.assertEqual(err.exception.code,"IDENTITY_CONFLICT")
            inspect.assert_not_called();smoke.assert_not_called();bridge.assert_not_called()

    def test_invocable_discovery_skips_invalid_path_before_limit(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("UPDATE invoke_registry SET installed_path='prefix'||char(0)||'suffix' WHERE idx=3")
            c.execute("UPDATE invoke_registry SET blocker='multi'||char(10)||'line' WHERE idx=4")
        a=types.SimpleNamespace(cmd="routes-list",kind="remote",invocable=True,limit=1)
        with patch.object(activation,"DENIED",{"fixture-denied","deny-marker"}),patch.object(pocket,"DB",self.db),patch.object(pocket,"parse",return_value=a),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pocket.main(),0)
        self.assertEqual([r["idx"] for r in json.loads(out.getvalue())],[4])

    def test_malformed_nonempty_entrypoint_is_not_admitted(self):
        malformed = ('{"type":"fixture","type":"other"}', '[{"type":"fixture"},3]',
                     '{"value":NaN}', '{"value":1e999}', '{"nested":{"x":1,"x":2}}')
        a=self.args([]);a.id="3";a.run=True
        for entrypoint in malformed:
            with self.subTest(entrypoint=entrypoint):
                with closing(sqlite3.connect(self.db)) as c,c:
                    c.execute("UPDATE invoke_registry SET entrypoint=? WHERE idx=3",(entrypoint,))
                with patch.object(pocket,"DB",self.db),patch.object(activation,"inspect") as inspect,patch.object(activation,"smoke") as smoke,patch.object(pocket,"mcp_call") as bridge:
                    with self.assertRaises(pocket.Refusal) as err:pocket.run_ref(a)
                    self.assertEqual(err.exception.code,"IDENTITY_CONFLICT")
                    with self.assertRaises(pocket.Refusal) as err:pocket.bound("fixture-ok",None,False)
                    self.assertEqual(err.exception.code,"IDENTITY_CONFLICT")
                    inspect.assert_not_called();smoke.assert_not_called();bridge.assert_not_called()
                self.assertEqual(activation.parse_entrypoints({"entrypoint":entrypoint}),[])
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("UPDATE invoke_registry SET entrypoint='[{}]' WHERE idx=3")
        self.assertEqual(activation.parse_entrypoints({"entrypoint":'[{}]'}),[{}])
        with patch.object(pocket,"DB",self.db),patch.object(activation,"inspect",return_value={"dir":"fixture"}) as inspect,patch.object(activation,"smoke",return_value={"exit_code":0}) as smoke,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(pocket.run_ref(a),0)
            inspect.assert_called_once();smoke.assert_called_once()

    def test_invocable_discovery_excludes_malformed_entrypoint_before_limit(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("UPDATE invoke_registry SET entrypoint='[{},false]' WHERE idx=3")
        a=types.SimpleNamespace(cmd="routes-list",kind="remote",invocable=True,limit=1)
        with patch.object(activation,"DENIED",{"fixture-denied","deny-marker"}),patch.object(pocket,"DB",self.db),patch.object(pocket,"parse",return_value=a),contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(pocket.main(),0)
        self.assertEqual([r["idx"] for r in json.loads(out.getvalue())],[4])

    def test_extreme_smoke_timeout_never_reaches_inspection_or_process(self):
        for timeout in (10**400,True,0,901,float("nan"),float("inf")):
            a=self.args([]);a.id="3";a.run=True;a.timeout=timeout
            with patch.object(pocket,"DB",self.db),patch.object(activation,"inspect",return_value={"dir":"fixture"}) as inspect,patch.object(activation,"smoke") as smoke:
                with self.assertRaises(pocket.Refusal) as err:pocket.run_ref(a)
                self.assertEqual(err.exception.code,"TIMEOUT_INVALID")
                inspect.assert_not_called();smoke.assert_not_called()
            with patch.object(activation.subprocess,"Popen") as spawn:
                with self.assertRaises(ValueError):activation.smoke({},timeout,[])
                spawn.assert_not_called()

    def test_route_query_identity_utf8_budget_before_registry_or_offline_call(self):
        for key in ("x"*4097,"é"*2049,chr(0xd800),"ultra."+chr(0xd800)):
            a=self.args([]);a.id=key
            with patch.object(pocket,"rows",return_value=[]) as rows,patch.object(pocket.core,"local") as local,patch.object(pocket,"mcp_call") as bridge:
                with self.assertRaises(pocket.Refusal) as err:pocket.run_ref(a)
                self.assertEqual(err.exception.code,"INPUT_INVALID")
                with self.assertRaises(pocket.Refusal) as err:pocket.bound(key,None,False)
                self.assertEqual(err.exception.code,"INPUT_INVALID")
                rows.assert_not_called();local.assert_not_called();bridge.assert_not_called()

    def test_view_substitution_cannot_supply_route_admission(self):
        for table in ("records","invoke_registry"):
            with self.subTest(table=table),closing(sqlite3.connect(self.db)) as c,c:
                c.execute(f"ALTER TABLE {table} RENAME TO backing")
                c.execute(f"CREATE VIEW {table} AS SELECT * FROM backing")
                c.commit()
                try:
                    a=self.args([]);a.id="3";a.run=True
                    with patch.object(pocket,"DB",self.db),patch.object(activation,"inspect",return_value={"dir":"fixture"}) as inspect,patch.object(activation,"smoke",return_value={"exit_code":0}) as smoke,patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,contextlib.redirect_stdout(io.StringIO()):
                        with self.assertRaises(pocket.Refusal) as err:pocket.run_ref(a)
                        self.assertEqual(err.exception.code,"CATALOG_QUERY_FAILED")
                        with self.assertRaises(pocket.Refusal) as err:pocket.bound("bound.fixture",None,False)
                        self.assertEqual(err.exception.code,"CATALOG_QUERY_FAILED")
                        inspect.assert_not_called();smoke.assert_not_called();bridge.assert_not_called()
                finally:
                    c.execute(f"DROP VIEW {table}")
                    c.execute(f"ALTER TABLE backing RENAME TO {table}")
        with patch.object(pocket,"DB",self.db),patch.object(pocket,"mcp_call",return_value={"status":"PLANNED"}) as bridge,contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(pocket.bound("bound.fixture",None,False),0)
            bridge.assert_called_once()
