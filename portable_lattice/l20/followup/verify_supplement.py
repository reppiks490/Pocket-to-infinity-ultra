"""L20-B fixed supplemental replay. Only pinned reviewed archive content can run."""
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import tempfile
import zipfile

MAX_ARCHIVE=256*1024
MAX_MEMBER=512*1024
MAX_EXPANDED=2*1024*1024
MAX_MEMBERS=64

INDEX = {'mission_claim_comment_id': 8244394360,
 'original_l20': {'included': False,
                  'pr': 150,
                  'sha256': '795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f'},
 'packs': {'E02': {'bytes': 30114,
                   'file': 'archives/Pocket-Lattice-E02-source.zip',
                   'members': ['portable_lattice/l01/e02/MANIFEST.json',
                               'portable_lattice/l01/e02/README.md',
                               'portable_lattice/l01/e02/SHA256SUMS',
                               'portable_lattice/l01/e02/VERIFICATION.json',
                               'portable_lattice/l01/e02/example.expected.json',
                               'portable_lattice/l01/e02/example.json',
                               'portable_lattice/l01/e02/quality_handoff.py',
                               'portable_lattice/l01/e02/test-transcript.txt',
                               'portable_lattice/l01/e02/test_quality_handoff.py',
                               'portable_lattice/l01/schema_drift.py',
                               'portable_lattice/l06/missingness.py',
                               'portable_lattice/l13/dictionary_renderer.py',
                               'portable_lattice/l14/inert_table.py',
                               'portable_lattice/l16/quarantine.py'],
                   'pr': 162,
                   'sha256': '8bb62715d75ef2327ab2d6149545036e426fac139d4a2765a96cf6a5e873006f',
                   'source_head': '43f945535dd97e478bd4f4fbadc0cf170d3c1d1a'},
           'E03': {'bytes': 22092,
                   'file': 'archives/Pocket-Lattice-E03-source.zip',
                   'members': ['MANIFEST.json',
                               'portable_lattice/l03/e03/README.md',
                               'portable_lattice/l03/e03/VERIFICATION.json',
                               'portable_lattice/l03/e03/example.expected.json',
                               'portable_lattice/l03/e03/example.json',
                               'portable_lattice/l03/e03/temporal_coverage.py',
                               'portable_lattice/l03/e03/test-transcript.txt',
                               'portable_lattice/l03/e03/test_temporal_coverage.py',
                               'portable_lattice/l03/grid_coverage.py',
                               'portable_lattice/l04/bitemporal.py',
                               'portable_lattice/l09/interval_ledger.py',
                               'portable_lattice/l19/coverage_report.py'],
                   'pr': 167,
                   'sha256': '009260b5b3bc06aa3375edf675f69fa7da97f88d7660ccce891b92ab1fc7896a',
                   'source_head': 'b4dd1f062a4e57436f85ee564382e6db9fef75e1'},
           'E04': {'bytes': 43612,
                   'file': 'archives/Pocket-Lattice-E04-source.zip',
                   'members': ['portable_lattice/l02/e04/README.md',
                               'portable_lattice/l02/e04/SHA256SUMS',
                               'portable_lattice/l02/e04/VERIFICATION.json',
                               'portable_lattice/l02/e04/example.expected.json',
                               'portable_lattice/l02/e04/example.json',
                               'portable_lattice/l02/e04/pipeline.py',
                               'portable_lattice/l02/e04/test_pipeline.py',
                               'portable_lattice/l02/multiset_delta.py',
                               'portable_lattice/l07/foreign_key_audit.py',
                               'portable_lattice/l08/crosswalk.py'],
                   'pr': 168,
                   'sha256': '15c35e98138ef5f42c8cf2f3011f974e0e25cda3e8e46c6f1b76ee7e59e9283e',
                   'source_head': 'd2c876c5f19bb18c39bbe95386833780bca481a8'},
           'E05': {'bytes': 60218,
                   'file': 'archives/Pocket-Lattice-E05-source.zip',
                   'members': ['MANIFEST.json',
                               'portable_lattice/l10/survey_flow.py',
                               'portable_lattice/l11/e05/README.md',
                               'portable_lattice/l11/e05/example.expected.json',
                               'portable_lattice/l11/e05/example.json',
                               'portable_lattice/l11/e05/test-red.txt',
                               'portable_lattice/l11/e05/test-transcript.txt',
                               'portable_lattice/l11/e05/test_workflow.py',
                               'portable_lattice/l11/e05/workflow.py',
                               'portable_lattice/l11/group_split.py',
                               'portable_lattice/l12/attrition.py'],
                   'pr': 175,
                   'sha256': '9434ff17627d147445f5641fcda49ac01eb76ef753d943e37607c5e0620fc062',
                   'source_head': 'd1fb3f82bcbd8554fff9dd264c873ae92e3f2860'},
           'E06': {'bytes': 19400,
                   'file': 'archives/Pocket-Lattice-E06-source.zip',
                   'members': ['MANIFEST.json',
                               'portable_lattice/l05/revision_audit.py',
                               'portable_lattice/l17/e06/README.md',
                               'portable_lattice/l17/e06/VERIFICATION.json',
                               'portable_lattice/l17/e06/example.expected.json',
                               'portable_lattice/l17/e06/example.json',
                               'portable_lattice/l17/e06/provenance_claims.py',
                               'portable_lattice/l17/e06/test-transcript.txt',
                               'portable_lattice/l17/e06/test_provenance_claims.py',
                               'portable_lattice/l17/provenance_dag.py',
                               'portable_lattice/l18/reconcile.py'],
                   'pr': 181,
                   'sha256': 'f7a3865e9fc71b4b0346362d46c8727c55e8954735fd76b35d9d78ab3a8a49d0',
                   'source_head': '4c52ab479d9c1048838ad2e3d3ce79b80e29aa59'},
           'L15-B': {'bytes': 50897,
                     'file': 'archives/Pocket-Lattice-L15-B-parity-source.zip',
                     'members': ['evidence/lattice/l15/MANIFEST.json',
                                 'evidence/lattice/l15/README.md',
                                 'evidence/lattice/l15/SHA256SUMS',
                                 'evidence/lattice/l15/VERIFICATION.json',
                                 'evidence/lattice/l15/fixture.json',
                                 'evidence/lattice/l15/parity.expected.json',
                                 'evidence/lattice/l15/parity_witness.py',
                                 'evidence/lattice/l15/test-transcript.txt',
                                 'evidence/lattice/l15/test_parity.py',
                                 'portable_lattice/l01/schema_drift.py',
                                 'portable_lattice/l15/nested_shape.py'],
                     'pr': 147,
                     'sha256': '54bb1c567ea1f241d5b9755b532cbcb297596ed814fea7f363c13b6caf3b0040',
                     'source_head': '467df46168762d2f7ef99bdb37aae0bcafea928a'}},
 'schema': 'pocket.lattice.l20-b.supplemental_acceptance.v1'}

# Literal independently reviewed entrypoints. No command is accepted from a manifest.
COMMANDS={
    "E02":("portable_lattice.l01.e02.test_quality_handoff","portable_lattice.l01.e02.quality_handoff",
           "portable_lattice/l01/e02/example.json","portable_lattice/l01/e02/example.expected.json",11),
    "E03":("portable_lattice.l03.e03.test_temporal_coverage","portable_lattice.l03.e03.temporal_coverage",
           "portable_lattice/l03/e03/example.json","portable_lattice/l03/e03/example.expected.json",9),
    "E04":("portable_lattice.l02.e04.test_pipeline","portable_lattice.l02.e04.pipeline",
           "portable_lattice/l02/e04/example.json","portable_lattice/l02/e04/example.expected.json",9),
    "E05":("portable_lattice.l11.e05.test_workflow","portable_lattice.l11.e05.workflow",
           "portable_lattice/l11/e05/example.json","portable_lattice/l11/e05/example.expected.json",6),
    "E06":("portable_lattice.l17.e06.test_provenance_claims","portable_lattice.l17.e06.provenance_claims",
           "portable_lattice/l17/e06/example.json","portable_lattice/l17/e06/example.expected.json",14),
    "L15-B":("evidence.lattice.l15.test_parity","evidence.lattice.l15.parity_witness",
             None,"evidence/lattice/l15/parity.expected.json",9),
}


def _require(condition,message):
    if not condition:
        raise ValueError(message)


def _sha(raw):
    return hashlib.sha256(raw).hexdigest()


def _bounded_read(path,maximum):
    _require(path.is_file() and not path.is_symlink(),"missing or nonregular input")
    _require(path.stat().st_size<=maximum,"file size exceeds bound")
    with path.open("rb") as f:
        raw=f.read(maximum+1)
    _require(len(raw)<=maximum,"file size exceeds bound")
    return raw


def _unique(pairs):
    result={}
    for k,v in pairs:
        _require(k not in result,"duplicate index key")
        result[k]=v
    return result


def _validate_archive(raw,spec):
    """Return verified in-memory archive members; no extraction or execution."""
    _require(type(raw) is bytes and len(raw)<=MAX_ARCHIVE,"archive size exceeds limit")
    _require(len(raw)==spec["bytes"] and _sha(raw)==spec["sha256"],"archive identity mismatch")
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as archive:
            infos=archive.infolist()
            _require(len(infos)<=MAX_MEMBERS,"member limit exceeded")
            names=set()
            folded=set()
            total=0
            for info in infos:
                name=info.filename
                parts=PurePosixPath(name).parts
                _require(info.orig_filename==name and bool(parts) and not name.startswith("/")
                         and not name.endswith("/") and name=="/".join(parts)
                         and all(re.fullmatch(r"[A-Za-z0-9_.-]+",p) and p not in (".","..") for p in parts),
                         "unsafe archive member path")
                mode=info.external_attr>>16
                _require(not info.is_dir() and stat.S_IFMT(mode)==stat.S_IFREG and not info.flag_bits&1,
                         "unsafe archive member type")
                _require(name not in names and name.casefold() not in folded,"duplicate archive member")
                names.add(name); folded.add(name.casefold())
                total+=info.file_size
                _require(info.file_size<=MAX_MEMBER and total<=MAX_EXPANDED,"expanded size exceeds bound")
            _require(names==set(spec["members"]) and len(names)==len(spec["members"]),"archive member inventory mismatch")
            _require(archive.testzip() is None,"archive member CRC mismatch")
            return {n:archive.read(n) for n in sorted(names)}
    except (zipfile.BadZipFile,RuntimeError,NotImplementedError,EOFError,OSError) as exc:
        raise ValueError("invalid archive structure or CRC") from exc


def preflight(root):
    """Verify index and every archive before any test or CLI runs."""
    root=Path(root)
    try:
        raw=_bounded_read(root/"MANIFEST.json",64*1024)
        stored=json.loads(raw.decode("utf-8","strict"),object_pairs_hook=_unique)
    except (ValueError,UnicodeError,RecursionError, OSError) as exc:
        raise ValueError("invalid supplemental index") from exc
    _require(json.dumps(stored,sort_keys=True)==json.dumps(INDEX,sort_keys=True),"supplemental index mismatch")
    archive_dir=root/"archives"
    _require(archive_dir.is_dir() and not archive_dir.is_symlink(),"invalid archive directory")
    expected={Path(spec["file"]).name for spec in INDEX["packs"].values()}
    _require({p.name for p in archive_dir.iterdir()}==expected,"supplemental archive inventory mismatch")
    data={}
    for name,spec in INDEX["packs"].items():
        raw=_bounded_read(root/spec["file"],MAX_ARCHIVE)
        _validate_archive(raw,spec)
        data[name]=raw
    return data


def _extract(files,destination):
    """Write already verified regular members under a newly created isolated root."""
    for name,raw in files.items():
        path=destination.joinpath(*PurePosixPath(name).parts)
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as f:
            f.write(raw)


def _run_component(name,raw):
    spec=INDEX["packs"][name]
    test_module,cli_module,fixture,expected,n=COMMANDS[name]
    files=_validate_archive(raw,spec)
    with tempfile.TemporaryDirectory(prefix="l20-b-"+name.lower()+"-") as tmp:
        root=Path(tmp)
        _extract(files,root)
        cmd=[sys.executable,"-E","-s","-B","-m"]
        # A minimal environment excludes caller-controlled PYTHONPATH and custom user sites.
        env={k:os.environ[k] for k in ("PATH","SYSTEMROOT","WINDIR","TMP","TEMP") if k in os.environ}
        def invoke(args,stdin=b""):
            return subprocess.run(cmd+args,cwd=root,input=stdin,capture_output=True,check=False,
                                  timeout=120,env=env)
        result=invoke(["unittest","-v",test_module])
        transcript=result.stdout+result.stderr
        match=re.search(rb"^Ran ([0-9]+) tests? in ",transcript,flags=re.MULTILINE)
        _require(result.returncode==0 and match is not None and int(match.group(1))==n
                 and transcript.rstrip().endswith(b"OK"),"fixed unittest replay failed")
        expected_output=files[expected]
        cli=invoke([cli_module],files[fixture] if fixture else b"")
        _require(cli.returncode==0 and cli.stderr==b"" and cli.stdout==expected_output,
                 "fixed CLI fixture comparison failed")
        return {"pr":spec["pr"],"source_head":spec["source_head"],"source_zip_sha256":spec["sha256"],
                "test_methods":int(match.group(1)),"cli_matches":1,"cli_output_sha256":_sha(cli.stdout)}


def verify(root):
    sources=preflight(root)
    result={name:_run_component(name,sources[name]) for name in COMMANDS}
    methods=sum(r["test_methods"] for r in result.values())
    matches=sum(r["cli_matches"] for r in result.values())
    _require(methods==58 and matches==6,"supplemental coverage count mismatch")
    return {"schema":"pocket.lattice.l20-b.replay_receipt.v1","original_l20":INDEX["original_l20"],
            "test_methods":methods,"exact_cli_matches":matches,"packs":result,
            "scope":"six fixed reviewed synthetic source archives only","network_or_live_validation_claimed":False}


def main():
    if len(sys.argv)!=1:
        print('{"error":"NO_ARGUMENTS_ALLOWED"}',file=sys.stderr)
        return 2
    try:
        result=verify(Path(__file__).resolve().parent)
    except (ValueError,OSError,subprocess.TimeoutExpired) as exc:
        print(json.dumps({"error":"VERIFICATION_FAILED","reason":str(exc)}),file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True,ensure_ascii=True,separators=(",",":")))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
