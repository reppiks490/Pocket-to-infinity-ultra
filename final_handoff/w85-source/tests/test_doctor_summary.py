import contextlib,io,json,pathlib,sys,unittest
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket
class DoctorSummary(unittest.TestCase):
    def run_doctor(self,args,inventory):
        with patch.object(sys,"argv",["pocket.py","doctor",*args]),patch.object(pocket,"inventory",return_value=inventory),contextlib.redirect_stdout(io.StringIO()) as o:
            code=pocket.main()
        return code,o.getvalue()
    def test_json_default_unchanged(self):
        x={"offline":{"registered":83,"node_on_path":True},"catalog_available":False,"bridge_present":False}
        code,out=self.run_doctor([],x)
        self.assertEqual(code,0);self.assertEqual(json.loads(out),x)
    def test_summary_does_not_equate_metadata_with_execution(self):
        x={"offline":{"registered":83,"node_on_path":False},"catalog_available":False,"catalog_status":"invalid","bridge_present":True}
        code,out=self.run_doctor(["--summary"],x)
        self.assertEqual(code,0)
        self.assertIn("83 registered",out)
        self.assertIn("Node unavailable",out)
        self.assertIn("Catalog: invalid",out)
        self.assertIn("Bridge: present; not a connectivity test",out)
    def test_legacy_inventory_present_is_not_runnable(self):
        x={"offline":{"registered":83,"node_on_path":True},"catalog_available":True,"bridge_present":True}
        code,out=self.run_doctor(["--summary"],x)
        self.assertEqual(code,0)
        self.assertIn("Catalog: present",out)
        self.assertIn("Node on PATH (version not tested)",out)
        self.assertIn("Registration is not a completed invocation.",out)
        self.assertNotIn("Catalog: ready",out)
    def test_ready_catalog_does_not_imply_connectivity(self):
        x={"offline":{"registered":83,"node_on_path":False},"catalog_available":True,"catalog_status":"ready","bridge_present":False}
        code,out=self.run_doctor(["--summary"],x)
        self.assertEqual(code,0)
        self.assertIn("Catalog: ready",out)
        self.assertIn("Bridge: missing",out)
        self.assertIn("Node unavailable",out)
        self.assertIn("Registration is not a completed invocation.",out)
    def test_summary_distinguishes_declared_counts_from_readiness(self):
        x={"offline":{"registered":83,"node_on_path":True},"catalog_available":True,
           "catalog_status":"ready","bridge_present":False,"total":3,"executable":2,"references":1}
        code,out=self.run_doctor(["--summary"],x)
        self.assertEqual(code,0)
        self.assertIn("Catalog: ready (structural inventory only)",out)
        self.assertIn("Declared catalog: 3 records; 2 local/remote; 1 references",out)
        x.update(catalog_status="invalid",catalog_available=False,total=None,executable=None,references=None)
        _,out=self.run_doctor(["--summary"],x)
        self.assertIn("Declared catalog: unknown",out)
        self.assertNotIn("3 records",out)
    def test_portable_root_with_spaces_and_unicode_is_read_only(self):
        import hashlib,os,shutil,subprocess,tempfile
        if not shutil.which("node"):
            self.skipTest("installed Node runtime not available")
        source=pathlib.Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            base=pathlib.Path(d);root=base/"portable test Ω";root.mkdir()
            other=base/"unrelated";other.mkdir()
            for name in ("pocket.py","offline_cli.py","activation.py","readiness.py","skill_audit.py"):
                shutil.copyfile(source/name,root/name)
            shutil.copytree(source/"offline",root/"offline")
            def state():
                return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in root.rglob("*") if p.is_file()}
            before=state()
            env={"PATH":os.environ["PATH"],"HOME":str(base),"TMPDIR":str(base),"LANG":"C.UTF-8"}
            def run(*args):
                result=subprocess.run([sys.executable,"-I","-B",str(root/"pocket.py"),*args],
                                      cwd=other,env=env,capture_output=True,timeout=30)
                self.assertEqual(result.returncode,0,result.stderr[:160])
                return result.stdout
            summary=run("doctor","--summary")
            self.assertIn(b"Catalog: missing",summary)
            self.assertIn(b"Registration is not a completed invocation.",summary)
            first=run("suggest","calculus","--limit","2")
            self.assertEqual(first,run("suggest","calculus","--limit","2"))
            self.assertEqual(before,state())
            self.assertFalse((root/"index").exists())
    def test_absent_or_caller_local_node_never_runs(self):
        import os,subprocess,tempfile
        root=pathlib.Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as d:
            other=pathlib.Path(d)
            marker=other/"unexpected-node-execution"
            fake=other/"node"
            fake.write_text("#!/bin/sh\nprintf unexpected > \"$HOME/unexpected-node-execution\"\n")
            fake.chmod(0o700)
            for path in ("",str(other)):
                with self.subTest(path=path):
                    env={"PATH":path,"HOME":d,"TMPDIR":d,"LANG":"C.UTF-8"}
                    def run(*args):
                        return subprocess.run([sys.executable,"-I","-B",str(root/"pocket.py"),*args],cwd=other,env=env,capture_output=True,timeout=10)
                    doc=run("doctor","--summary")
                    self.assertEqual(doc.returncode,0,doc.stderr)
                    self.assertIn(b"Node unavailable",doc.stdout)
                    call=run("suggest","calculus")
                    self.assertEqual(call.returncode,4,call.stderr)
                    self.assertEqual(json.loads(call.stdout)["error_code"],"RUNTIME_UNAVAILABLE")
                    self.assertFalse(marker.exists())
    def test_get_names_are_exact_and_numeric_ids_match_invoke_contract(self):
        import sqlite3,tempfile,types
        from contextlib import closing
        with tempfile.TemporaryDirectory() as d:
            db=pathlib.Path(d)/"catalog.sqlite"
            with closing(sqlite3.connect(db)) as c,c:
                c.executescript("CREATE TABLE records(idx,kind,name COLLATE NOCASE); INSERT INTO records VALUES(2,'local','exact'),(1,'remote','exact'),(3,'local','EXACT'),('1','local','text idx');")
            def get(name):
                with patch.object(pocket,"DB",db),patch.object(pocket,"parse",return_value=types.SimpleNamespace(cmd="get",name=name)),contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(pocket.main(),0)
                    return json.loads(out.getvalue())
            self.assertEqual([x["idx"] for x in get("exact")],[1,2])
            self.assertEqual([x["idx"] for x in get("EXACT")],[3])
            self.assertEqual([x["idx"] for x in get("0001")],[1])
            for name in ("\u0661","9"*19):
                with self.subTest(name=name), self.assertRaises(pocket.Refusal) as err:
                    get(name)
                self.assertEqual(err.exception.code,"INVALID_ID")
    def test_summary_reports_identity_counts_without_execution_claim(self):
        x={"offline":{"registered":83,"node_on_path":True},"catalog_available":True,"catalog_status":"ready","bridge_present":False,
           "total":4,"executable":2,"references":2,"registry":{"rows":4,"identity_status":"checked","identity_matched_rows":1,"identity_unmatched_or_ambiguous_rows":3}}
        _,out=self.run_doctor(["--summary"],x)
        self.assertIn("Registry identity: 1 matched; 3 unmatched/ambiguous",out)
        self.assertIn("Registration is not a completed invocation.",out)
        x["registry"]["identity_matched_rows"]=5
        _,out=self.run_doctor(["--summary"],x)
        self.assertIn("Registry identity: unknown",out)
        self.assertNotIn("5 matched",out)
    def test_smoke_path_count_only_when_identity_evidence_is_consistent(self):
        x={"offline":{"registered":83,"node_on_path":True},"catalog_available":True,"catalog_status":"ready","bridge_present":False,
           "registry":{"rows":4,"identity_status":"checked","identity_matched_rows":2,"identity_unmatched_or_ambiguous_rows":2,"distinct_valid_smoke_paths":1}}
        _,out=self.run_doctor(["--summary"],x)
        self.assertIn("Matched smoke paths: 1 (inspection only)",out)
        for value in (None,True,3):
            x["registry"]["distinct_valid_smoke_paths"]=value
            _,out=self.run_doctor(["--summary"],x)
            self.assertIn("Matched smoke paths: unknown",out)
        x["registry"]["distinct_valid_smoke_paths"]=1
        x["catalog_available"]=False
        _,out=self.run_doctor(["--summary"],x)
        self.assertIn("Catalog: unknown",out)
        self.assertIn("Registry identity: unknown",out)
        self.assertIn("Matched smoke paths: unknown",out)
    def test_search_prioritizes_offline_namespace_case_insensitively(self):
        import types,tempfile
        with tempfile.TemporaryDirectory() as d:
            db=pathlib.Path(d)/"catalog.sqlite";db.touch()
            a=types.SimpleNamespace(cmd="search",query="ULTRA.FIXTURE",kind=None,limit=1)
            local={"name":"ultra.fixture","origin":"ultra_offline"}
            legacy={"name":"ULTRA.FIXTURE","origin":"fixture"}
            with patch.object(pocket,"DB",db),patch.object(pocket,"parse",return_value=a),patch.object(pocket,"registry_search",return_value=[legacy]),patch.object(pocket,"local_rows",return_value=[local]),contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(pocket.main(),0)
            self.assertEqual(json.loads(out.getvalue()),[local])
    def test_summary_distinguishes_malformed_metadata_from_identity(self):
        x={"offline":{"registered":83,"node_on_path":True},"catalog_available":True,"catalog_status":"ready","bridge_present":False,
           "registry":{"rows":4,"identity_status":"checked","identity_matched_rows":4,"identity_unmatched_or_ambiguous_rows":0,"distinct_valid_smoke_paths":1,"metadata_invalid_rows":3}}
        _,out=self.run_doctor(["--summary"],x)
        self.assertIn("Registry identity: 4 matched; 0 unmatched/ambiguous",out)
        self.assertIn("Malformed invocation metadata: 3 rows",out)
        for n in (None,True,5):
            x["registry"]["metadata_invalid_rows"]=n
            _,out=self.run_doctor(["--summary"],x)
            self.assertIn("Malformed invocation metadata: unknown",out)
    def test_smoke_path_count_cannot_exceed_metadata_valid_rows(self):
        x={"offline":{"registered":83,"node_on_path":True},"catalog_available":True,"catalog_status":"ready","bridge_present":False,
           "registry":{"rows":4,"identity_status":"checked","identity_matched_rows":4,"identity_unmatched_or_ambiguous_rows":0,"distinct_valid_smoke_paths":2,"metadata_invalid_rows":3}}
        _,out=self.run_doctor(["--summary"],x)
        self.assertIn("Malformed invocation metadata: 3 rows",out)
        self.assertIn("Matched smoke paths: unknown",out)
        self.assertNotIn("Matched smoke paths: 2",out)
        x["registry"]["distinct_valid_smoke_paths"]=1
        _,out=self.run_doctor(["--summary"],x)
        self.assertIn("Matched smoke paths: 1 (inspection only)",out)
    def test_get_invalid_catalog_record_refuses_without_partial_output(self):
        import sqlite3,tempfile,types
        from contextlib import closing
        with tempfile.TemporaryDirectory() as d:
            db=pathlib.Path(d)/"catalog.sqlite"
            with closing(sqlite3.connect(db)) as c,c:
                c.executescript("CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT,description TEXT); INSERT INTO records VALUES(1,'local','valid','fixture'),(2,'local','bad',x'FF'),(3,'local','broken',CAST(x'FF' AS TEXT));")
            for name in ("2","broken"):
                with self.subTest(name=name),patch.object(pocket,"DB",db),patch.object(pocket,"parse",return_value=types.SimpleNamespace(cmd="get",name=name)),contextlib.redirect_stdout(io.StringIO()) as out:
                    with self.assertRaises(pocket.Refusal) as err:pocket.main()
                    self.assertEqual(err.exception.code,"CATALOG_QUERY_FAILED")
                    self.assertEqual(out.getvalue(),"")
            with patch.object(pocket,"DB",db),patch.object(pocket,"parse",return_value=types.SimpleNamespace(cmd="get",name="valid")),contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(pocket.main(),0)
            self.assertEqual(json.loads(out.getvalue())[0]["description"],"fixture")
    def test_invalid_exact_lookup_input_refuses_before_any_lookup(self):
        import types
        for name in (""," ","name\x00suffix","name\n",chr(0xd800),"é"*2049,True):
            with self.subTest(name_type=type(name)),patch.object(pocket,"parse",return_value=types.SimpleNamespace(cmd="get",name=name)),patch.object(pocket,"rows") as rows,patch.object(pocket.core,"local") as local:
                with self.assertRaises(pocket.Refusal) as err:pocket.main()
                self.assertEqual(err.exception.code,"INPUT_INVALID")
                rows.assert_not_called();local.assert_not_called()
    def test_discovery_query_byte_budget_applies_without_catalog_or_bridge(self):
        import types,tempfile
        with tempfile.TemporaryDirectory() as d:
            db=pathlib.Path(d)/"absent"
            for cmd in ("search","routes"):
                for query in ("x"*4097,"é"*2049,chr(0xd800),"a"+chr(0)+"b",True):
                    a=types.SimpleNamespace(cmd=cmd,query=query,kind=None,limit=1)
                    with patch.object(pocket,"DB",db),patch.object(pocket,"parse",return_value=a),patch.object(pocket,"registry_search") as catalog,patch.object(pocket,"local_rows",return_value=[]) as local,patch.object(pocket,"mcp_call",return_value=[]) as bridge:
                        with self.assertRaises(pocket.Refusal) as err:pocket.main()
                        self.assertEqual(err.exception.code,"INPUT_INVALID")
                        catalog.assert_not_called();local.assert_not_called();bridge.assert_not_called()
            a=types.SimpleNamespace(cmd="search",query="é"*2048,kind=None,limit=1)
            with patch.object(pocket,"DB",db),patch.object(pocket,"parse",return_value=a),patch.object(pocket,"local_rows",return_value=[]) as local,contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(pocket.main(),0)
                local.assert_called_once_with(a.query,None,limit=a.limit)

    def test_direct_local_discovery_refuses_before_manifest_read(self):
        with patch.object(pocket.core,"manifest") as manifest:
            with self.assertRaises(pocket.Refusal) as err:pocket.local_rows("é"*2049)
            self.assertEqual(err.exception.code,"INPUT_INVALID")
            manifest.assert_not_called()

    def test_summary_surfaces_consistent_base_record_identity_health(self):
        x={"offline":{"registered":83,"node_on_path":True},"catalog_available":True,"catalog_status":"ready","bridge_present":False,
           "total":7,"executable":4,"references":3,"registry":{"record_identity_status":"checked",
           "record_valid_id_rows":4,"record_distinct_valid_ids":3,"record_invalid_id_rows":3,
           "record_duplicate_surplus_rows":1,"record_invalid_identity_rows":1}}
        _,out=self.run_doctor(["--summary"],x)
        self.assertIn("Record IDs: 3 distinct valid; 3 invalid rows; 1 duplicate surplus",out)
        self.assertIn("Malformed record identities: 1",out)
        for field,bad in (("record_valid_id_rows",5),("record_distinct_valid_ids",4),("record_invalid_id_rows",True),
                          ("record_duplicate_surplus_rows",3),("record_invalid_identity_rows",8)):
            old=x["registry"][field];x["registry"][field]=bad
            _,out=self.run_doctor(["--summary"],x)
            self.assertIn("Record IDs: unknown",out)
            self.assertIn("Malformed record identities: unknown",out)
            x["registry"][field]=old
        x["catalog_available"]=False
        _,out=self.run_doctor(["--summary"],x)
        self.assertIn("Record IDs: unknown",out)

    def test_exact_get_requires_ordinary_record_table(self):
        import sqlite3,tempfile,types
        from contextlib import closing
        with tempfile.TemporaryDirectory() as d:
            db=pathlib.Path(d)/"catalog.sqlite"
            with closing(sqlite3.connect(db)) as c,c:
                c.executescript("CREATE TABLE backing(idx,kind,name); INSERT INTO backing VALUES(1,'local','fixture'); CREATE VIEW records AS SELECT * FROM backing;")
            a=types.SimpleNamespace(cmd="get",name="fixture")
            with patch.object(pocket,"DB",db),patch.object(pocket,"parse",return_value=a),contextlib.redirect_stdout(io.StringIO()) as out:
                with self.assertRaises(pocket.Refusal) as err:pocket.main()
                self.assertEqual(err.exception.code,"CATALOG_QUERY_FAILED")
                self.assertEqual(out.getvalue(),"")

    def test_doctor_numeric_lookup_limit_is_explicit_and_consistent(self):
        x={"offline":{"registered":83,"node_on_path":True},"catalog_available":True,"catalog_status":"ready","bridge_present":False,
           "total":2,"executable":2,"references":0,"registry":{"record_identity_status":"checked",
           "record_valid_id_rows":2,"record_distinct_valid_ids":2,"record_invalid_id_rows":0,
           "record_duplicate_surplus_rows":0,"record_invalid_identity_rows":0,
           "record_ids_above_numeric_lookup":1,"numeric_lookup_max_ascii_digits":18}}
        _,out=self.run_doctor(["--summary"],x)
        self.assertIn("Numeric lookup (18 digits): 1 distinct record IDs above limit",out)
        for bad in (3,True,None):
            x["registry"]["record_ids_above_numeric_lookup"]=bad
            _,out=self.run_doctor(["--summary"],x)
            self.assertIn("Numeric lookup: unknown",out)

if __name__=="__main__":unittest.main()
