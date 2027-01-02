"""Fixed joined-source replay from the original L20 and L20-B archives."""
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

L20_SHA="795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f"
L20_B_SHA="619051d20f1b7eb000e5ce7b5c3ae72f425b484eec9ac409e112eeae0745148c"
MAIN_READBACK_SHA="021e80f8efcdb9bbd86012e9052c000d3d34920eb06197904657453011eeaac6"
MAIN_PIN="b5a2ec877391b710e84a3487b6f91e3673b2d107"
PR150_HEAD="940daed74a4fbd49b7b0081f69174cfbfae42867"
MAX_ZIP=2*1024*1024
MAX_MEMBER=1024*1024
MAX_EXPANDED=4*1024*1024
MAX_MEMBERS=400

PACKS = {'E02': {'bytes': 30114,
         'file': 'archives/Pocket-Lattice-E02-source.zip',
         'head': '43f945535dd97e478bd4f4fbadc0cf170d3c1d1a',
         'pr': 162,
         'sha256': '8bb62715d75ef2327ab2d6149545036e426fac139d4a2765a96cf6a5e873006f'},
 'E03': {'bytes': 22092,
         'file': 'archives/Pocket-Lattice-E03-source.zip',
         'head': 'b4dd1f062a4e57436f85ee564382e6db9fef75e1',
         'pr': 167,
         'sha256': '009260b5b3bc06aa3375edf675f69fa7da97f88d7660ccce891b92ab1fc7896a'},
 'E04': {'bytes': 43612,
         'file': 'archives/Pocket-Lattice-E04-source.zip',
         'head': 'd2c876c5f19bb18c39bbe95386833780bca481a8',
         'pr': 168,
         'sha256': '15c35e98138ef5f42c8cf2f3011f974e0e25cda3e8e46c6f1b76ee7e59e9283e'},
 'E05': {'bytes': 60218,
         'file': 'archives/Pocket-Lattice-E05-source.zip',
         'head': 'd1fb3f82bcbd8554fff9dd264c873ae92e3f2860',
         'pr': 175,
         'sha256': '9434ff17627d147445f5641fcda49ac01eb76ef753d943e37607c5e0620fc062'},
 'E06': {'bytes': 19400,
         'file': 'archives/Pocket-Lattice-E06-source.zip',
         'head': '4c52ab479d9c1048838ad2e3d3ce79b80e29aa59',
         'pr': 181,
         'sha256': 'f7a3865e9fc71b4b0346362d46c8727c55e8954735fd76b35d9d78ab3a8a49d0'},
 'L15-B': {'bytes': 50897,
           'file': 'archives/Pocket-Lattice-L15-B-parity-source.zip',
           'head': '467df46168762d2f7ef99bdb37aae0bcafea928a',
           'pr': 147,
           'sha256': '54bb1c567ea1f241d5b9755b532cbcb297596ed814fea7f363c13b6caf3b0040'}}

ORIGINAL_COUNTS = {'E01': 3,
 'L01': 13,
 'L02': 15,
 'L03': 16,
 'L04': 12,
 'L05': 11,
 'L06': 15,
 'L07': 10,
 'L08': 12,
 'L09': 5,
 'L10': 15,
 'L11': 10,
 'L12': 12,
 'L13': 5,
 'L14': 11,
 'L15': 19,
 'L16': 13,
 'L17': 11,
 'L18': 12,
 'L19': 4}

# Fixed commands explicitly equivalent to the original standalone acceptance lists.
FIXED=(('l01','schema_drift'),('l02','multiset_delta'),('l03','grid_coverage'),
       ('l04','bitemporal'),('l05','revision_audit'),('l06','missingness'),
       ('l07','foreign_key_audit'),('l08','crosswalk'),('l09','interval_ledger'),
       ('l10','survey_flow'),('l11','group_split'),('l12','attrition'),
       ('l13','dictionary_renderer'),('l14','inert_table'),('l15','nested_shape'),
       ('l16','quarantine'),('l17','provenance_dag'),('l18','reconcile'),
       ('l19','coverage_report'))
ADDITIONAL={
    "E01":("portable_lattice.evidence_pipeline.test_pipeline","portable_lattice.evidence_pipeline.pipeline",
           "portable_lattice/evidence_pipeline/example.json","portable_lattice/evidence_pipeline/example.expected.json",3),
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


def require(cond,message):
    if not cond:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_pin(path,pin):
    require(path.is_file() and not path.is_symlink(),"missing or nonregular source")
    with path.open("rb") as f:
        raw=f.read(MAX_ZIP+1)
    require(len(raw)<=MAX_ZIP and sha(raw)==pin,"source identity mismatch")
    return raw


def unpack(raw,pin):
    require(len(raw)<=MAX_ZIP and sha(raw)==pin,"source archive SHA mismatch")
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            infos=z.infolist()
            require(len(infos)<=MAX_MEMBERS,"member limit")
            names=set();folded=set();total=0
            for i in infos:
                name=i.filename;parts=PurePosixPath(name).parts
                require(i.orig_filename==name and parts and not name.startswith("/")
                        and not name.endswith("/") and name=="/".join(parts)
                        and all(re.fullmatch(r"[A-Za-z0-9_.-]+",p) and p not in (".","..") for p in parts),
                        "unsafe member path")
                require(not i.is_dir() and stat.S_IFMT(i.external_attr>>16)==stat.S_IFREG and not i.flag_bits&1,
                        "unsafe member type")
                require(name not in names and name.casefold() not in folded,"duplicate archive path")
                names.add(name);folded.add(name.casefold());total+=i.file_size
                require(i.file_size<=MAX_MEMBER and total<=MAX_EXPANDED,"expanded size limit")
            require(z.testzip() is None,"CRC mismatch")
            return {n:z.read(n) for n in sorted(names)}
    except (zipfile.BadZipFile,RuntimeError,NotImplementedError,OSError,EOFError) as exc:
        raise ValueError("invalid source ZIP") from exc


def build(original_path,supplement_path):
    original=unpack(read_pin(original_path,L20_SHA),L20_SHA)
    supplemental=unpack(read_pin(supplement_path,L20_B_SHA),L20_B_SHA)
    require({p for p in supplemental if p.startswith("archives/")}=={v["file"] for v in PACKS.values()},
            "supplemental nested inventory mismatch")
    archives={"L20":original}
    for name,spec in PACKS.items():
        raw=supplemental[spec["file"]]
        require(len(raw)==spec["bytes"],"nested source size mismatch")
        archives[name]=unpack(raw,spec["sha256"])
    versions={}
    for source,files in archives.items():
        for path,raw in files.items():
            versions.setdefault(path,{})[source]=raw
    tree={};duplicates={};conflicts={}
    for path,items in sorted(versions.items()):
        first=next(iter(items.values()))
        if any(raw!=first for raw in items.values()):
            # Only the pre-observed root MANIFEST conflict can be excluded.
            require(path=="MANIFEST.json" and set(items)=={"L20","E03","E05","E06"},
                    "unexpected conflicting path: "+path)
            conflicts[path]={"policy":"exclude all from joined root; preserve exact variants separately",
                             "sources":{s:sha(raw) for s,raw in items.items()}}
        else:
            tree[path]=first
            if len(items)>1:
                duplicates[path]={"sha256":sha(first),"sources":sorted(items),"byte_equal":True}
    require(set(conflicts)=={"MANIFEST.json"},"unexpected root collision inventory")
    require(len(duplicates)==19,"unexpected duplicate implementation count")
    return tree,duplicates,conflicts,archives


def _run(root,args,stdin=b""):
    env={k:os.environ[k] for k in ("PATH","SYSTEMROOT","WINDIR","TMP","TEMP") if k in os.environ}
    env["PYTHONDONTWRITEBYTECODE"]="1"
    proc=subprocess.run([sys.executable,"-B","-E","-s",*args],cwd=root,input=stdin,
                        capture_output=True,timeout=120,env=env,check=False)
    require(proc.returncode==0,"reviewed fixed check failed: "+str(args[-1]))
    return proc


def tests(root,mod,count):
    proc=_run(root,["-m","unittest","-v",mod])
    text=proc.stdout+proc.stderr
    match=re.search(rb"^Ran ([0-9]+) tests? in ",text,flags=re.MULTILINE)
    require(match is not None and int(match.group(1))==count and text.rstrip().endswith(b"OK"),
            "unittest count or status mismatch: "+mod)
    return int(match.group(1))


def fixture(root,args,src,expected):
    p=_run(root,args,(root/src).read_bytes() if src else b"")
    require(not p.stderr and p.stdout==(root/expected).read_bytes(),"CLI fixture mismatch: "+expected)
    return {"input":src,"expected":expected,"sha256":sha(p.stdout)}


def replay(original,supplement,main_receipt):
    tree,duplicates,conflicts,archives=build(original,supplement)
    require(sha(main_receipt)==MAIN_READBACK_SHA,"main readback evidence digest mismatch")
    main=json.loads(main_receipt)
    require(main["main_pin"]==MAIN_PIN and main["main_execution"] is False,"main evidence inconsistent")
    main_paths={row["path"] for row in main["l01_files"]}
    require(main_paths=={name for name in tree if name.startswith("portable_lattice/l01/") and "/e02/" not in name},
            "main L01 path inventory mismatch")
    for row in main["l01_files"]:
        require(row["matches_original_l20"] is True and sha(tree[row["path"]])==row["sha256"],
                "main L01 source mismatch")
    result={}
    with tempfile.TemporaryDirectory(prefix="l20-c-joined-") as tmp:
        root=Path(tmp)
        for path,raw in tree.items():
            target=root.joinpath(*PurePosixPath(path).parts)
            target.parent.mkdir(parents=True,exist_ok=True)
            with target.open("xb") as f:f.write(raw)
        for lane,module in FIXED:
            d=root/"portable_lattice"/lane
            count=tests(d,"test_"+module,ORIGINAL_COUNTS[lane.upper()])
            pairs=(("example.encode.json","example.encode.expected.json"),("example.decode.json","example.decode.expected.json")) if lane=="l14" else ((("example.jsonl" if lane=="l16" else "example.json"),"example.expected.json"),)
            fixtures=[fixture(d,[module+".py"],src,exp) for src,exp in pairs]
            result[lane.upper()]={"methods":count,"fixtures":fixtures}
        for mission,(test_mod,module,src,exp,count) in ADDITIONAL.items():
            result[mission]={"methods":tests(root,test_mod,count),"fixtures":[fixture(root,["-m",module],src,exp)]}
        actual={p.relative_to(root).as_posix():sha(p.read_bytes()) for p in root.rglob("*") if p.is_file()}
        expected={k:sha(v) for k,v in tree.items()}
        require(actual==expected,"joined tree mutated during tests: "+json.dumps({"added":sorted(set(actual)-set(expected)),"missing":sorted(set(expected)-set(actual)),"changed":sorted(k for k in set(actual)&set(expected) if actual[k]!=expected[k])}))
    methods=sum(r["methods"] for r in result.values())
    comparisons=sum(len(r["fixtures"]) for r in result.values())
    require(methods==282 and comparisons==27,"joined replay coverage count mismatch")
    return {"schema":"pocket.lattice.l20-c.joined_source_evidence.v1",
            "main_pin":MAIN_PIN,"pr150_head":PR150_HEAD,"main_readback_sha256":MAIN_READBACK_SHA,
            "original_l20_sha256":L20_SHA,"supplement_sha256":L20_B_SHA,"supplement_sources":PACKS,
            "main_l01_files_exact":len(main_paths),"main_code_executed":False,
            "joined_file_hashes":expected,"identical_duplicate_paths":duplicates,"conflicting_metadata_paths":conflicts,
            "test_methods":methods,"exact_cli_matches":comparisons,"component_suites":result,
            "excluded_verifiers":["portable_lattice/l20/test_verify.py","L20-B standalone verifier suite"],
            "qualification":"joined reviewed synthetic source behavior only; no main merge, production or live data claim"}


def main():
    try:
        require(len(sys.argv)==3,"expected original L20 and L20-B ZIP paths")
        main_receipt=Path(__file__).with_name("MAIN_READBACK.json").read_bytes()
        result=replay(Path(sys.argv[1]),Path(sys.argv[2]),main_receipt)
    except (ValueError,OSError,subprocess.TimeoutExpired) as e:
        print(json.dumps({"error":"JOINED_REPLAY_FAILED","reason":str(e)}),file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True,indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
