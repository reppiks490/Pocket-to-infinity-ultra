from contextlib import closing
import pathlib, sqlite3, tempfile, types, unittest, sys
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket

class LiteralSearch(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db=pathlib.Path(tmp.name)/"catalog # test.sqlite"
        conn=sqlite3.connect(self.db)
        try:
            conn.executescript("""CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT,description TEXT,origin TEXT,url TEXT,status TEXT);
            CREATE TABLE ref_install(idx INTEGER,class TEXT,installed_status TEXT);
            CREATE TABLE invoke_registry(idx INTEGER,kind TEXT,name TEXT,invoke_status TEXT,installed_path TEXT,blocker TEXT);
            INSERT INTO records VALUES
             (1,'local','other','percent','fixture','','ready'),
             (2,'remote','literal%','x','fixture','','ready'),
             (3,'local','under_score','x','fixture','','ready'),
             (4,'remote','underXscore','x','fixture','','ready'),
             (5,'local','exact','x','fixture','','ready'),
             (6,'remote','exact','x','fixture','','ready'),
             (7,'local','exact_plus','x','fixture','','ready');""")
            conn.execute("INSERT INTO records VALUES(8,'local',?,'x','fixture','','ready')", (r"path\name",))
            conn.commit()
        finally:
            conn.close()
    def search(self,query,kind=None,limit=20):
        with patch.object(pocket,"DB",self.db):
            return [x["idx"] for x in pocket.registry_search(types.SimpleNamespace(query=query,kind=kind,limit=limit))]
    def test_percent_is_literal(self):
        self.assertEqual(self.search("%"),[2])
    def test_underscore_is_literal(self):
        self.assertEqual(self.search("under_score"),[3])
    def test_backslash_is_literal(self):
        self.assertEqual(self.search("\\"),[8])
    def test_exact_name_before_partial_and_kind_filter(self):
        self.assertEqual(self.search("exact"),[5,6,7])
        self.assertEqual(self.search("exact","remote"),[6])
        self.assertEqual(self.search("exact",limit=1),[5])
    def test_empty_bounded_and_missing(self):
        self.assertEqual(len(self.search("",limit=2)),2)
        self.assertEqual(self.search("not present"),[])

    def test_nul_query_refused_before_registry_read(self):
        with patch.object(pocket,"rows") as rows:
            with self.assertRaises(pocket.Refusal) as err:
                pocket.registry_search(types.SimpleNamespace(query="literal\x00suffix",kind=None,limit=20))
            self.assertEqual(err.exception.code,"INPUT_INVALID")
            rows.assert_not_called()

    def test_exact_case_rank_independent_of_catalog_collation(self):
        with closing(sqlite3.connect(self.db)) as c, c:
            c.executescript("ALTER TABLE records RENAME TO old_records;"
                            "CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT COLLATE NOCASE,description TEXT,origin TEXT,url TEXT,status TEXT);"
                            "INSERT INTO records SELECT * FROM old_records;"
                            "INSERT INTO records VALUES(0,'local','EXACT','x','fixture','','ready');")
        self.assertEqual(self.search("exact"), [5,6,0,7])

    def test_ambiguous_child_rows_do_not_multiply_search_results(self):
        with closing(sqlite3.connect(self.db)) as c, c:
            c.executescript("INSERT INTO ref_install VALUES(5,'a','ready'),(5,'b','blocked');"
                            "INSERT INTO invoke_registry VALUES(5,'local','exact','active','one',''),(5,'local','exact','blocked','two','denied');"
                            "INSERT INTO ref_install VALUES(6,'single','ready');"
                            "INSERT INTO invoke_registry VALUES(6,'remote','exact','active','safe','');")
        with patch.object(pocket,"DB",self.db):
            rows=pocket.registry_search(types.SimpleNamespace(query="exact",kind=None,limit=3))
        self.assertEqual([r["idx"] for r in rows],[5,6,7])
        self.assertEqual((rows[0]["ref_match_count"],rows[0]["invoke_match_count"]),(2,2))
        self.assertIsNone(rows[0]["ref_class"])
        self.assertIsNone(rows[0]["invoke_status"])
        self.assertEqual((rows[1]["ref_match_count"],rows[1]["invoke_match_count"]),(1,1))
        self.assertEqual(rows[1]["ref_class"],"single")
        self.assertEqual(rows[1]["invoke_status"],"active")
        self.assertEqual((rows[2]["ref_match_count"],rows[2]["invoke_match_count"]),(0,0))

    def test_invalid_text_child_id_never_supplies_status(self):
        with closing(sqlite3.connect(self.db)) as c, c:
            c.executescript("DROP TABLE ref_install;"
                            "CREATE TABLE ref_install(idx,class,installed_status);"
                            "INSERT INTO ref_install VALUES('5','text-id','ready');")
        with patch.object(pocket,"DB",self.db):
            rows=pocket.registry_search(types.SimpleNamespace(query="exact",kind="local",limit=1))
        self.assertEqual(rows[0]["idx"],5)
        self.assertEqual(rows[0]["ref_match_count"],0)
        self.assertIsNone(rows[0]["ref_class"])

    def test_duplicate_base_ids_disclosed_without_consuming_limit(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executescript("INSERT INTO records VALUES(5,'remote','exact','conflict','fixture','','ready');"
                            "INSERT INTO invoke_registry VALUES(5,'local','exact','active','other','');")
        with patch.object(pocket,"DB",self.db):
            rows=pocket.registry_search(types.SimpleNamespace(query="exact",kind=None,limit=3))
        self.assertEqual([r["idx"] for r in rows],[5,6,7])
        self.assertEqual(rows[0]["record_match_count"],2)
        for key in ("name","kind","description","invoke_status"):
            self.assertIsNone(rows[0][key])
        self.assertEqual(rows[1]["record_match_count"],1)
        self.assertEqual(rows[1]["name"],"exact")

    def test_nonmatching_duplicate_identity_still_marked_ambiguous(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executescript("INSERT INTO records VALUES(5,'remote','elsewhere','conflict','fixture','','ready');"
                            "INSERT INTO records VALUES(NULL,'local','exact','invalid','fixture','','ready');")
        with patch.object(pocket,"DB",self.db):
            rows=pocket.registry_search(types.SimpleNamespace(query="exact",kind=None,limit=3))
        self.assertEqual([r["idx"] for r in rows],[5,6,7])
        self.assertEqual(rows[0]["record_match_count"],2)
        self.assertIsNone(rows[0]["name"])

    def test_mismatched_child_identity_cannot_supply_active_status(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executescript("INSERT INTO invoke_registry VALUES(5,'local','EXACT','active','wrong','');"
                            "INSERT INTO invoke_registry VALUES(6,'remote','exact','active','matched','');")
        with patch.object(pocket,"DB",self.db):
            results=pocket.registry_search(types.SimpleNamespace(query="exact",kind=None,limit=3))
        self.assertEqual(results[0]["invoke_match_count"],1)
        self.assertEqual(results[0]["invoke_identity_match"],0)
        self.assertEqual(results[1]["invoke_identity_match"],1)
        self.assertIsNone(results[0]["invoke_status"])
        self.assertIsNone(results[0]["installed_path"])
        self.assertEqual(results[1]["invoke_status"],"active")

    def test_malformed_base_identity_cannot_publish_invocation_status(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("INSERT INTO records VALUES(9,'local','corrupt'||char(0)||'suffix','fixture query','fixture','','ready')")
            c.execute("INSERT INTO invoke_registry VALUES(9,'local','corrupt'||char(0)||'suffix','active','path','')")
        with patch.object(pocket,"DB",self.db):
            r=pocket.registry_search(types.SimpleNamespace(query="fixture query",kind=None,limit=3))[0]
        self.assertEqual(r["idx"],9)
        self.assertEqual(r["record_identity_valid"],0)
        self.assertIsNone(r["name"])
        self.assertIsNone(r["invoke_status"])

    def test_nontext_metadata_is_null_not_unserializable_bytes(self):
        import json
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("UPDATE records SET description=x'00FF',url=x'ABCDEF' WHERE idx=5")
            c.execute("INSERT INTO invoke_registry VALUES(5,'local','exact','active',x'00FF','')")
            c.execute("INSERT INTO ref_install VALUES(5,x'00FF','ready')")
        with patch.object(pocket,"DB",self.db):
            row=pocket.registry_search(types.SimpleNamespace(query="exact",kind=None,limit=1))[0]
        self.assertEqual(row["name"],"exact")
        self.assertEqual(row["record_identity_valid"],1)
        self.assertEqual(row["invoke_status"],"active")
        for key in ("description","url","installed_path","ref_class"):
            self.assertIsNone(row[key])
        self.assertEqual(set(row["nontext_metadata_fields"]),{"description","url","installed_path","ref_class"})
        json.dumps(row,allow_nan=False)

    def test_invalid_utf8_metadata_refuses_without_partial_discovery(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("UPDATE records SET description=CAST(x'FF' AS TEXT) WHERE idx=5")
        with self.assertRaises(pocket.Refusal) as err:
            self.search("exact")
        self.assertEqual(err.exception.code,"CATALOG_QUERY_FAILED")
        self.assertEqual(self.search("under_score"),[3])

    def test_invalid_utf8_identity_refuses_without_partial_discovery(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("UPDATE records SET name=CAST(x'FF' AS TEXT),description='exact' WHERE idx=5")
        with self.assertRaises(pocket.Refusal) as err:
            self.search("exact")
        self.assertEqual(err.exception.code,"CATALOG_QUERY_FAILED")
        self.assertEqual(self.search("under_score"),[3])

    def test_direct_search_requires_bounded_integer_limit_before_read(self):
        for n in (0,-1,501,True,1.5,"2"):
            with self.subTest(n=n),patch.object(pocket,"rows") as rows:
                with self.assertRaises(pocket.Refusal) as err:
                    self.search("exact",limit=n)
                self.assertEqual(err.exception.code,"INVALID_LIMIT")
                rows.assert_not_called()
        self.assertEqual(self.search("exact",limit=500),[5,6,7])

    def test_search_query_byte_budget_and_utf8_before_read(self):
        for query in ("x"*4097,"é"*2049,chr(0xd800)):
            with self.subTest(size=len(query)),patch.object(pocket,"rows") as rows:
                with self.assertRaises(pocket.Refusal) as err:self.search(query)
                self.assertEqual(err.exception.code,"INPUT_INVALID")
                rows.assert_not_called()
        self.assertEqual(self.search("é"*2048),[])

    def test_ascii_case_insensitive_exact_name_outranks_partial_local(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("INSERT INTO records VALUES(0,'local','TARGET-extra','x','fixture','','ready')")
            c.execute("INSERT INTO records VALUES(9,'remote','TARGET','x','fixture','','ready')")
            c.execute("INSERT INTO records VALUES(10,'remote','target','x','fixture','','ready')")
        self.assertEqual(self.search("target",limit=3),[10,9,0])
        self.assertEqual(self.search("TARGET",limit=1),[9])

    def test_name_substring_outranks_metadata_only_matches(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("INSERT INTO records VALUES(0,'local','unrelated','needle','fixture','','ready')")
            c.execute("INSERT INTO records VALUES(9,'remote','prefix-needle','x','fixture','','ready')")
            c.execute("INSERT INTO records VALUES(10,'local','prefix-needle','x','fixture','','ready')")
            c.execute("INSERT INTO records VALUES(11,'skill','prefix-needle','x','fixture','','ready')")
            c.execute("INSERT INTO records VALUES(12,'remote','unrelated','x','needle','','ready')")
        self.assertEqual(self.search("needle",limit=5),[10,9,11,0,12])
        self.assertEqual(self.search("needle",limit=2),[10,9])
        self.assertEqual(self.search("needle","remote"),[9,12])

    def test_literal_prefix_outranks_infix_across_kind_ties(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("INSERT INTO records VALUES(0,'local','other-needle','x','fixture','','ready')")
            c.execute("INSERT INTO records VALUES(9,'remote','needle-tool','x','fixture','','ready')")
            c.execute("INSERT INTO records VALUES(10,'local','Needle-tool','x','fixture','','ready')")
            c.execute("INSERT INTO records VALUES(11,'skill','needle-reference','x','fixture','','ready')")
        self.assertEqual(self.search("needle",limit=4),[10,9,11,0])
        self.assertEqual(self.search("needle",limit=1),[10])

    def test_literal_percent_prefix_not_wildcard(self):
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("INSERT INTO records VALUES(0,'local','other%mark','x','fixture','','ready')")
            c.execute("INSERT INTO records VALUES(9,'remote','%mark-tool','x','fixture','','ready')")
            c.execute("INSERT INTO records VALUES(10,'local','other-mark','x','fixture','','ready')")
        self.assertEqual(self.search("%mark"),[9,0])

    def test_views_cannot_supply_discovery_rows(self):
        from unittest.mock import patch
        for table in ("records","invoke_registry","ref_install"):
            with self.subTest(table=table),closing(sqlite3.connect(self.db)) as c,c:
                c.execute(f"ALTER TABLE {table} RENAME TO stored")
                c.execute(f"CREATE VIEW {table} AS SELECT * FROM stored")
                c.commit()
                try:
                    with self.assertRaises(pocket.Refusal) as err:self.search("exact")
                    self.assertEqual(err.exception.code,"CATALOG_QUERY_FAILED")
                finally:
                    c.execute(f"DROP VIEW {table}")
                    c.execute(f"ALTER TABLE stored RENAME TO {table}")
        self.assertEqual(self.search("exact"),[5,6,7])
