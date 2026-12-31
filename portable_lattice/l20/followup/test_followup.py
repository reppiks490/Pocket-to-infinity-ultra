"""Tests of the supplemental verifier's non-executing refusal paths."""
import copy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import verify_supplement as subject

ROOT=Path(__file__).resolve().parent

class VerifyTests(unittest.TestCase):
    def test_preflight_real_index_and_hashes(self):
        raw=subject.preflight(ROOT)
        self.assertEqual(set(raw),{"E02","E03","E04","E05","E06","L15-B"})
        for name,archive in raw.items():
            self.assertEqual(hashlib.sha256(archive).hexdigest(),subject.INDEX["packs"][name]["sha256"])

    def test_missing_tampered_and_extra_archives_refused_before_run(self):
        for change in ("missing","tampered","extra","manifest"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as d:
                root=Path(d);(root/"archives").mkdir()
                raw=(ROOT/"MANIFEST.json").read_bytes()
                (root/"MANIFEST.json").write_bytes(raw)
                for n in subject.INDEX["packs"].values():
                    file=n["file"];(root/file).write_bytes((ROOT/file).read_bytes())
                first=next(iter(subject.INDEX["packs"].values()))["file"]
                if change=="missing":(root/first).unlink()
                if change=="tampered":(root/first).write_bytes(b"corrupt")
                if change=="extra":(root/"archives"/"extra.zip").write_bytes(b"x")
                if change=="manifest":(root/"MANIFEST.json").write_bytes(b"{}")
                with patch.object(subject,"_run_component") as mocked:
                    with self.assertRaises(ValueError):
                        subject.verify(root)
                    mocked.assert_not_called()

    def test_hostile_members_refused(self):
        for kind in ("traversal","absolute","symlink","duplicate","directory","unknown"):
            with self.subTest(kind=kind):
                buf=io.BytesIO()
                with zipfile.ZipFile(buf,"w") as z:
                    names=["good.py"]
                    if kind=="traversal":names=["../bad.py"]
                    elif kind=="absolute":names=["/bad.py"]
                    elif kind=="duplicate":names=["good.py","good.py"]
                    elif kind=="directory":names=["good.py/"]
                    elif kind=="unknown":names=["good.py","extra.py"]
                    for n in names:
                        info=zipfile.ZipInfo(n)
                        info.create_system=3
                        info.external_attr=(0o120777 if kind=="symlink" else 0o100644)<<16
                        z.writestr(info,b"x")
                raw=buf.getvalue()
                spec={"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),
                      "members":names if kind not in ("unknown",) else ["good.py"]}
                with self.assertRaises(ValueError):
                    subject._validate_archive(raw,spec)

    def test_crc_corruption_even_when_hash_is_adjusted(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w",compression=zipfile.ZIP_STORED) as z:
            info=zipfile.ZipInfo("good.py");info.create_system=3;info.external_attr=0o100644<<16
            z.writestr(info,b"unique_test_bytes")
        raw=buf.getvalue().replace(b"unique_test_bytes",b"UNIQUE_test_bytes")
        spec={"sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"members":["good.py"]}
        with self.assertRaisesRegex(ValueError,"CRC"):
            subject._validate_archive(raw,spec)

if __name__=="__main__":
    unittest.main()
