import unittest,tempfile,pathlib,sqlite3,sys
from contextlib import closing
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import pocket,offline_cli
class CatalogHealth(unittest.TestCase):
    def inventory(self,p):
        with patch.object(pocket,"DB",p),patch.object(offline_cli,"manifest",return_value={"tools":[{"pack":"fixture"}],"digest":"synthetic"}),patch.object(offline_cli,"node_runtime",return_value="/fixture/node"):
            return pocket.inventory()
    def test_missing(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"missing.sqlite"
            x=self.inventory(p)
            self.assertFalse(x["catalog_available"]);self.assertEqual(x["catalog_status"],"missing")
            self.assertEqual(x["offline"]["registered"],1);self.assertFalse(p.exists())
    def test_invalid_present(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"bad.sqlite"
            with closing(sqlite3.connect(p)) as db, db: db.execute("CREATE TABLE unrelated(id INTEGER)")
            before=p.read_bytes(); x=self.inventory(p)
            self.assertFalse(x["catalog_available"]);self.assertEqual(x["catalog_status"],"invalid")
            self.assertIsNone(x["total"]);self.assertEqual(x["offline"]["registered"],1)
            self.assertEqual(p.read_bytes(),before)
    def test_valid(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"valid.sqlite"
            with closing(sqlite3.connect(p)) as db, db:
                db.executescript("CREATE TABLE records(kind TEXT); CREATE TABLE invoke_registry(idx INTEGER,name TEXT,installed_path TEXT,invoke_status TEXT,entrypoint TEXT); INSERT INTO records VALUES ('local'),('tool');")
            before=p.read_bytes();x=self.inventory(p)
            self.assertTrue(x["catalog_available"]);self.assertEqual(x["catalog_status"],"ready")
            self.assertEqual((x["total"],x["executable"],x["references"]),(2,1,1));self.assertEqual(x["offline"]["registered"],1)
            self.assertEqual(x["registry"]["identity_status"],"unavailable");self.assertIsNone(x["registry"]["identity_matched_rows"])
            self.assertEqual(x["registry"]["record_identity_status"],"unavailable")
            self.assertIsNone(x["registry"]["record_invalid_id_rows"])
            self.assertEqual(p.read_bytes(),before)
    def test_blank_or_control_kind_does_not_publish_partial_counts(self):
        for kind in ("", " ", "\t", "\u00a0", "local\x00alias"):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as d:
                p=pathlib.Path(d)/"catalog.sqlite"
                with closing(sqlite3.connect(p)) as db, db:
                    db.executescript("CREATE TABLE records(kind TEXT); CREATE TABLE invoke_registry(idx INTEGER,name TEXT,installed_path TEXT,invoke_status TEXT,entrypoint TEXT);")
                    db.executemany("INSERT INTO records VALUES (?)",[("local",),(kind,)])
                before=p.read_bytes();x=self.inventory(p)
                self.assertEqual(x["catalog_status"],"invalid")
                self.assertFalse(x["catalog_available"])
                self.assertIsNone(x["total"])
                self.assertEqual(x["offline"]["registered"],1)
                self.assertEqual(p.read_bytes(),before)
    def test_catalog_kind_counts_are_binary_even_under_nocase(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"catalog.sqlite"
            with closing(sqlite3.connect(p)) as db, db:
                db.executescript("CREATE TABLE records(kind TEXT COLLATE NOCASE); CREATE TABLE invoke_registry(idx INTEGER,name TEXT,installed_path TEXT,invoke_status TEXT,entrypoint TEXT); INSERT INTO records VALUES ('LOCAL'),('local'),('remote');")
            before=p.read_bytes(); x=self.inventory(p)
            self.assertEqual((x["total"],x["executable"],x["references"]),(3,2,1))
            self.assertEqual((x["local"],x["LOCAL"]),(1,1))
            self.assertEqual(p.read_bytes(),before)
    def test_counts_and_invocation_rows_share_one_read_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"catalog.sqlite"
            connect=sqlite3.connect
            with closing(connect(p)) as db, db:
                self.assertEqual(db.execute("PRAGMA journal_mode=WAL").fetchone()[0],"wal")
                db.executescript("CREATE TABLE records(kind TEXT); CREATE TABLE invoke_registry(idx INTEGER,name TEXT,installed_path TEXT,invoke_status TEXT,entrypoint TEXT); INSERT INTO records VALUES ('local'); INSERT INTO invoke_registry VALUES(1,'one','','metadata_only','');")
            changed=[]
            class Reader:
                def __init__(self,*args,**kwargs):self.db=connect(*args,**kwargs)
                @property
                def row_factory(self):return self.db.row_factory
                @row_factory.setter
                def row_factory(self,value):self.db.row_factory=value
                def close(self):self.db.close()
                def create_function(self,*args,**kwargs):return self.db.create_function(*args,**kwargs)
                def execute(self,sql,*args):
                    result=self.db.execute(sql,*args)
                    if sql.startswith("SELECT kind,count(*)") and not changed:
                        with closing(connect(p)) as writer, writer:
                            writer.execute("INSERT INTO records VALUES ('remote')")
                            writer.execute("INSERT INTO invoke_registry VALUES(2,'two','','metadata_only','')")
                        changed.append(True)
                    return result
            with patch.object(pocket.sqlite3,"connect",side_effect=Reader):
                x=self.inventory(p)
            self.assertEqual(changed,[True])
            self.assertEqual(x["total"],1)
            self.assertEqual(x["registry"]["rows"],1)
            self.assertEqual(self.inventory(p)["total"],2)
    def test_identity_match_counts_distinct_from_declared_status(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"catalog.sqlite"
            with closing(sqlite3.connect(p)) as db,db:
                db.executescript("CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT); CREATE TABLE invoke_registry(idx INTEGER,kind TEXT,name TEXT,installed_path TEXT,invoke_status TEXT,entrypoint TEXT); INSERT INTO records VALUES(1,'local','one'),(2,'remote','other'),(3,'remote','three'),(3,'skill','conflict'); INSERT INTO invoke_registry VALUES(1,'local','one','','metadata_only',''),(2,'remote','two','','metadata_only',''),(3,'remote','three','','metadata_only',''),(4,'remote','four','','metadata_only','');")
            before=p.read_bytes()
            report=self.inventory(p)
            self.assertEqual(report["registry"]["classes"],{"metadata_only":4})
            self.assertEqual(report["registry"]["identity_status"],"checked")
            self.assertEqual(report["registry"]["identity_matched_rows"],1)
            self.assertEqual(report["registry"]["identity_unmatched_or_ambiguous_rows"],3)
            self.assertEqual(p.read_bytes(),before)
    def test_smoke_paths_only_inspected_for_exact_unique_identity(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"catalog.sqlite"
            with closing(sqlite3.connect(p)) as db,db:
                db.executescript("CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT); CREATE TABLE invoke_registry(idx INTEGER,kind TEXT,name TEXT,installed_path TEXT,invoke_status TEXT,entrypoint TEXT); INSERT INTO records VALUES(1,'tool','matched'),(2,'tool','different'); INSERT INTO invoke_registry VALUES(1,'tool','matched','','invocable_now',''),(2,'tool','conflict','','invocable_now','');")
            with patch.object(pocket.activation,"inspect",side_effect=lambda row,_:{"dir":str(row["idx"])}) as inspect:
                report=self.inventory(p)
            self.assertEqual(report["registry"]["classes"],{"declared_active":2})
            self.assertEqual(report["registry"]["distinct_valid_smoke_paths"],1)
            self.assertEqual([call.args[0]["idx"] for call in inspect.call_args_list],[1])
    def test_legacy_unknown_identity_does_not_inspect_active_path(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"catalog.sqlite"
            with closing(sqlite3.connect(p)) as db,db:
                db.executescript("CREATE TABLE records(kind TEXT); CREATE TABLE invoke_registry(idx INTEGER,name TEXT,installed_path TEXT,invoke_status TEXT,entrypoint TEXT); INSERT INTO records VALUES ('tool'); INSERT INTO invoke_registry VALUES(1,'legacy','','invocable_now','');")
            with patch.object(pocket.activation,"inspect") as inspect:
                report=self.inventory(p)
            self.assertEqual(report["registry"]["identity_status"],"unavailable")
            self.assertEqual(report["registry"]["classes"],{"declared_active":1})
            self.assertIsNone(report["registry"]["distinct_valid_smoke_paths"])
            inspect.assert_not_called()
    def test_malformed_matching_identity_is_not_counted_or_inspected(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"catalog.sqlite"
            with closing(sqlite3.connect(p)) as db,db:
                db.executescript("CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT); CREATE TABLE invoke_registry(idx INTEGER,kind TEXT,name TEXT,installed_path TEXT,invoke_status TEXT,entrypoint TEXT); INSERT INTO records VALUES(1,'tool','bad'||char(0)||'suffix'); INSERT INTO invoke_registry VALUES(1,'tool','bad'||char(0)||'suffix','','invocable_now','');")
            with patch.object(pocket.activation,"inspect",return_value={"dir":"fixture"}) as inspect:
                report=self.inventory(p)
            self.assertEqual(report["registry"]["identity_matched_rows"],0)
            self.assertEqual(report["registry"]["identity_unmatched_or_ambiguous_rows"],1)
            self.assertEqual(report["registry"]["distinct_valid_smoke_paths"],0)
            inspect.assert_not_called()
    def test_malformed_route_metadata_is_declared_but_not_inspected(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"catalog.sqlite"
            with closing(sqlite3.connect(p)) as db,db:
                db.executescript("CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT); CREATE TABLE invoke_registry(idx INTEGER,kind TEXT,name TEXT,installed_path TEXT,invoke_status TEXT,entrypoint TEXT,blocker TEXT); INSERT INTO records VALUES(1,'tool','one'),(2,'tool','two'),(3,'tool','three'),(4,'tool','four'); INSERT INTO invoke_registry VALUES(1,'tool','one','','invocable_now',x'7b7d',''),(2,'tool','two','',x'00FF','',''),(3,'tool','three','','invocable_now','',''),(4,'tool','four','','invocable_now','',x'00FF');")
            with patch.object(pocket.activation,"inspect",return_value={"dir":"fixture"}) as inspect:
                report=self.inventory(p)
            self.assertTrue(report["catalog_available"])
            self.assertEqual(report["registry"]["metadata_invalid_rows"],3)
            self.assertEqual(report["registry"]["classes"],{"declared_active":3,"other_or_unknown":1})
            self.assertEqual(report["registry"]["distinct_valid_smoke_paths"],1)
            self.assertEqual([call.args[0]["idx"] for call in inspect.call_args_list],[3])
    def test_invalid_active_entrypoint_json_is_not_inspected(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"catalog.sqlite"
            with closing(sqlite3.connect(p)) as db,db:
                db.executescript("CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT); CREATE TABLE invoke_registry(idx INTEGER,kind TEXT,name TEXT,installed_path TEXT,invoke_status TEXT,entrypoint TEXT); INSERT INTO records VALUES(1,'tool','one'),(2,'tool','two'),(3,'tool','three'),(4,'tool','four');")
                db.executemany("INSERT INTO invoke_registry VALUES(?, 'tool', ?, '', ?, ?)", [(1,'one','invocable_now','{bad'),(2,'two','invocable_now','42'),(3,'three','invocable_now','[]'),(4,'four','metadata_only','legacy hint')])
            with patch.object(pocket.activation,"inspect",return_value={"dir":"fixture"}) as inspect:
                report=self.inventory(p)
            self.assertEqual(report["registry"]["classes"],{"declared_active":3,"metadata_only":1})
            self.assertEqual(report["registry"]["metadata_invalid_rows"],2)
            self.assertEqual([call.args[0]["idx"] for call in inspect.call_args_list],[3])
    def test_control_characters_in_status_and_path_are_invalid_metadata(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"catalog.sqlite"
            with closing(sqlite3.connect(p)) as db,db:
                db.executescript("CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT); CREATE TABLE invoke_registry(idx INTEGER,kind TEXT,name TEXT,installed_path TEXT,invoke_status TEXT,entrypoint TEXT,blocker TEXT); INSERT INTO records VALUES(1,'tool','one'),(2,'tool','two'),(3,'tool','three');")
                db.executemany("INSERT INTO invoke_registry VALUES(?,'tool',?,?,?,?,?)",[(1,'one','broken\x00suffix','invocable_now','[]',''),(2,'two','','invocable_now\n','[]',''),(3,'three','','invocable_now','[]','multi\nline note')])
            with patch.object(pocket.activation,"inspect",return_value={"dir":"fixture"}) as inspect:
                report=self.inventory(p)
            self.assertEqual(report["registry"]["classes"],{"declared_active":2,"other_or_unknown":1})
            self.assertEqual(report["registry"]["metadata_invalid_rows"],2)
            self.assertEqual([call.args[0]["idx"] for call in inspect.call_args_list],[3])
    def test_active_entrypoint_rejects_ambiguous_or_nonobject_entries(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"catalog.sqlite"
            with closing(sqlite3.connect(p)) as db,db:
                db.executescript("CREATE TABLE records(idx INTEGER,kind TEXT,name TEXT); CREATE TABLE invoke_registry(idx INTEGER,kind TEXT,name TEXT,installed_path TEXT,invoke_status TEXT,entrypoint TEXT);")
                values=[(1,'duplicate','{"type":"fixture","type":"other"}'),(2,'scalar','[{"type":"fixture"},1]'),(3,'nonfinite','{"x":NaN}'),(4,'valid','[{"type":"fixture"}]')]
                db.executemany("INSERT INTO records VALUES(?,'tool',?)",[(i,n) for i,n,_ in values])
                db.executemany("INSERT INTO invoke_registry VALUES(?,'tool',?,'','invocable_now',?)",values)
            with patch.object(pocket.activation,"inspect",return_value={"dir":"fixture"}) as inspect:
                report=self.inventory(p)
            self.assertEqual(report["registry"]["classes"],{"declared_active":4})
            self.assertEqual(report["registry"]["metadata_invalid_rows"],3)
            self.assertEqual([c.args[0]["idx"] for c in inspect.call_args_list],[4])
    def test_raw_record_counts_distinguish_invalid_and_duplicate_identities(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"catalog.sqlite"
            with closing(sqlite3.connect(p)) as db,db:
                db.executescript("CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint); INSERT INTO records VALUES(1,'local','one'),(1,'local','duplicate'),(2,'remote','two'),('3','local','text ID'),(NULL,'tool','missing ID'),(-1,'tool','negative'),(4,'tool','');")
            before=p.read_bytes()
            r=self.inventory(p)
            self.assertTrue(r["catalog_available"])
            self.assertEqual(r["total"],7)
            self.assertEqual(r["registry"]["record_valid_id_rows"],4)
            self.assertEqual(r["registry"]["record_distinct_valid_ids"],3)
            self.assertEqual(r["registry"]["record_invalid_id_rows"],3)
            self.assertEqual(r["registry"]["record_duplicate_surplus_rows"],1)
            self.assertEqual(r["registry"]["record_invalid_identity_rows"],1)
            self.assertEqual(p.read_bytes(),before)

    def test_views_cannot_supply_authoritative_catalog_counts(self):
        for view in ("records","invoke_registry"):
            with self.subTest(view=view),tempfile.TemporaryDirectory() as d:
                p=pathlib.Path(d)/"catalog.sqlite"
                with closing(sqlite3.connect(p)) as db,db:
                    db.executescript("CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint); INSERT INTO records VALUES(1,'local','fixture'); INSERT INTO invoke_registry VALUES(1,'local','fixture','','invocable_now','[]');")
                    db.execute(f"ALTER TABLE {view} RENAME TO backing")
                    db.execute(f"CREATE VIEW {view} AS SELECT * FROM backing")
                before=p.read_bytes()
                with patch.object(pocket.activation,"inspect",return_value={"dir":"fixture"}) as inspect:
                    x=self.inventory(p)
                self.assertFalse(x["catalog_available"])
                self.assertEqual(x["catalog_status"],"invalid")
                self.assertIsNone(x["total"])
                inspect.assert_not_called()
                self.assertEqual(before,p.read_bytes())

    def test_catalog_discloses_numeric_lookup_limit_without_invalidating_storage_ids(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"catalog.sqlite"
            with closing(sqlite3.connect(p)) as db,db:
                db.executescript("CREATE TABLE records(idx,kind,name); CREATE TABLE invoke_registry(idx,kind,name,installed_path,invoke_status,entrypoint); INSERT INTO records VALUES(999999999999999999,'local','within'),(1000000000000000000,'remote','above'); INSERT INTO invoke_registry VALUES(999999999999999999,'local','within','','metadata_only',''),(1000000000000000000,'remote','above','','metadata_only','');")
            x=self.inventory(p)
            self.assertEqual(x["registry"]["record_distinct_valid_ids"],2)
            self.assertEqual(x["registry"]["record_invalid_id_rows"],0)
            self.assertEqual(x["registry"]["record_ids_above_numeric_lookup"],1)
            self.assertEqual(x["registry"]["numeric_lookup_max_ascii_digits"],18)

if __name__=="__main__": unittest.main()
