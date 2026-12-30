import pathlib,sqlite3,tempfile,unittest,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import restore
class RestoreRegistryIntegrity(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=pathlib.Path(t.name)
        (self.root/"index").mkdir()
        self.db=self.root/"index/catalog.sqlite"
    def make(self,rows):
        c=sqlite3.connect(self.db)
        try:
            c.execute("CREATE TABLE records(idx,kind)")
            c.executemany("INSERT INTO records VALUES (?,?)",rows)
            c.commit()
        finally:c.close()
    def test_text_id_refused(self):
        self.make([(1,"local"),("two","remote")])
        with self.assertRaises(restore.Refusal):
            restore.check_registry(self.root,{"total":2,"local":1,"remote":1})
    def test_negative_id_refused(self):
        self.make([(-1,"local"),(2,"remote")])
        with self.assertRaises(restore.Refusal):
            restore.check_registry(self.root,{"total":2,"local":1,"remote":1})
    def test_empty_kind_refused(self):
        self.make([(1,"local"),(2,"")])
        with self.assertRaises(restore.Refusal):
            restore.check_registry(self.root,{"total":2,"local":1,"remote":0})
    def test_integer_ids_and_reference_kind_valid(self):
        self.make([(1,"local"),(2,"remote"),(3,"skill")])
        self.assertEqual(restore.check_registry(self.root,{"total":3,"local":1,"remote":1}),{"total":3,"local":1,"remote":1})

    def test_whitespace_kind_refused(self):
        self.make([(1,"local"),(2,"\u00a0")])
        with self.assertRaises(restore.Refusal):
            restore.check_registry(self.root,{"total":2,"local":1,"remote":0})
    def test_shm_sidecar_refused(self):
        self.make([(1,"local")])
        self.db.with_name("catalog.sqlite-shm").write_bytes(b"synthetic")
        with self.assertRaises(restore.Refusal):
            restore.check_registry(self.root,{"total":1,"local":1,"remote":0})

    def test_registry_exact_kind_counts_under_nocase(self):
        from contextlib import closing
        with closing(sqlite3.connect(self.db)) as c, c:
            c.executescript("CREATE TABLE records(idx,kind COLLATE NOCASE); INSERT INTO records VALUES(1,'LOCAL'),(2,'local'),(3,'remote');")
        before=self.db.read_bytes()
        with self.assertRaises(restore.Refusal):
            restore.check_registry(self.root,{"total":3,"local":2,"remote":1})
        self.assertEqual(restore.check_registry(self.root,{"total":3,"local":1,"remote":1}),{"total":3,"local":1,"remote":1})
        self.assertEqual(self.db.read_bytes(),before)

    def test_corrupted_ancillary_page_refused_despite_expected_counts(self):
        from contextlib import closing
        self.make([(1,"local")])
        with closing(sqlite3.connect(self.db)) as c,c:
            c.executescript("CREATE TABLE ancillary(x); INSERT INTO ancillary VALUES(1);")
            page_size=c.execute("PRAGMA page_size").fetchone()[0]
            page=c.execute("SELECT rootpage FROM sqlite_master WHERE name='ancillary'").fetchone()[0]
        with self.db.open("r+b") as f:
            f.seek((page-1)*page_size);f.write(b"\xff")
        with self.assertRaises(restore.Refusal) as err:restore.check_registry(self.root,{"total":1,"local":1,"remote":0})
        self.assertIn("integrity",str(err.exception))

    def test_registry_change_after_read_is_refused(self):
        from unittest.mock import patch
        self.make([(1,"local"),(2,"remote")])
        real=sqlite3.connect
        class Reader:
            def __init__(self,*args,**kwargs):self.db=real(*args,**kwargs)
            def __getattr__(self,name):return getattr(self.db,name)
            def close(self):
                self.db.close()
                with real(path) as writer:
                    writer.execute("UPDATE records SET kind='other' WHERE idx=2")
                writer.close()
        path=self.db
        with patch.object(restore.sqlite3,"connect",side_effect=Reader):
            with self.assertRaises(restore.Refusal) as err:
                restore.check_registry(self.root,{"total":2,"local":1,"remote":1})
            self.assertIn("changed",str(err.exception))
        self.assertEqual(restore.check_registry(self.root,{"total":2,"local":1,"remote":0})["remote"],0)


class ArchiveNameBinding(unittest.TestCase):
    def test_named_parts_belong_to_whole_archive(self):
        import hashlib
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d);data=b"synthetic";digest=hashlib.sha256(data).hexdigest()
            sums=root/"SHA256SUMS"
            sums.write_text(digest+"  archive.tar.gz\n"+digest+"  unrelated.tar.gz.part-0\n")
            with self.assertRaises(restore.Refusal):
                restore.manifest(root,"SHA256SUMS",None)
            sums.write_text(digest+"  archive.tar.gz\n"+digest+"  archive.tar.gz.part-0\n")
            self.assertEqual(restore.manifest(root,"SHA256SUMS",None)[3],[("archive.tar.gz.part-0",digest)])

class FileManifestPin(unittest.TestCase):
    def test_exact_pin_and_wrong_pin(self):
        import hashlib
        with tempfile.TemporaryDirectory() as d:
            base=pathlib.Path(d); root=base/"body";root.mkdir(); parts=base/"parts";parts.mkdir()
            (root/"file").write_bytes(b"fixture")
            content=(hashlib.sha256(b"fixture").hexdigest()+"  file\n").encode()
            (parts/"files.sha256").write_bytes(content)
            digest=hashlib.sha256(content).hexdigest()
            with self.assertRaises(restore.Refusal):
                restore.check_files(parts,"files.sha256",root,10,"0"*64)
            (base/"checked.sqlite").unlink(missing_ok=True)
            result=restore.check_files(parts,"files.sha256",root,10,digest)
            self.assertEqual(result["file_manifest_sha256"],digest)
            self.assertEqual(result["listed_files"],1)
    def test_file_manifest_comment_lines_share_bounded_budget(self):
        import hashlib
        with tempfile.TemporaryDirectory() as d:
            base=pathlib.Path(d);root=base/"body";root.mkdir();parts=base/"parts";parts.mkdir()
            (root/"file").write_bytes(b"fixture")
            entry=hashlib.sha256(b"fixture").hexdigest()+"  file\n"
            path=parts/"files.sha256"
            path.write_text("# comment\n"*1025+entry)
            with self.assertRaises(restore.Refusal) as err: restore.check_files(parts,path.name,root,1)
            self.assertIn("line budget",str(err.exception))
            (base/"checked.sqlite").unlink(missing_ok=True)
            path.write_text("# comment\n"*1024+entry)
            self.assertEqual(restore.check_files(parts,path.name,root,1)["listed_files"],1)

    def test_cli_wrong_pin_never_publishes(self):
        import gzip, hashlib, subprocess, json
        from test_restore import tar_bytes
        with tempfile.TemporaryDirectory() as d:
            base=pathlib.Path(d);parts=base/"parts";parts.mkdir();dest=base/"restored"
            data=gzip.compress(tar_bytes([("file",b"fixture")]))
            digest=hashlib.sha256(data).hexdigest()
            (parts/"part-0").write_bytes(data)
            (parts/"SHA256SUMS").write_text(digest+"  archive.tar.gz\n"+digest+"  part-0\n")
            (parts/"files.sha256").write_text(hashlib.sha256(b"fixture").hexdigest()+"  file\n")
            p=subprocess.run([sys.executable,"-I","-B",str(pathlib.Path(restore.__file__)),"--parts-dir",str(parts),"--dest",str(dest),"--files-sums","files.sha256","--files-manifest-sha256","0"*64],capture_output=True,timeout=10)
            self.assertEqual(p.returncode,1)
            self.assertEqual(json.loads(p.stderr)["reason"],"file manifest SHA-256 mismatch")
            self.assertFalse(dest.exists())
            self.assertFalse(list(base.glob(".pocket-stage-*")))
            args=[sys.executable,"-I","-B",str(pathlib.Path(restore.__file__)),"--parts-dir",str(parts),"--dest",str(dest),"--files-sums","files.sha256","--files-manifest-sha256",hashlib.sha256((parts/"files.sha256").read_bytes()).hexdigest()]
            p=subprocess.run(args,capture_output=True,timeout=10)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertEqual((dest/"file").read_bytes(),b"fixture")
            self.assertEqual(json.loads(p.stdout)["listed_files"],1)


class LinkReadback(unittest.TestCase):
    def test_mismatched_symlink_readback_refused(self):
        import io,tarfile
        from test_restore import tar_bytes
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)/"body";root.mkdir()
            raw=tar_bytes([("file",b"x"),("alias",(tarfile.SYMTYPE,"file"))])
            with tempfile.TemporaryFile("w+t") as links,patch.object(restore.os,"readlink",return_value="wrong"):
                with self.assertRaises(restore.Refusal) as err:restore.unpack(io.BytesIO(raw),root,links,1024,10)
            self.assertIn("symlink readback",str(err.exception))

