"""L20-D: pinned archive portability replay, fixed runtime/locale/TZ matrix."""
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
from concurrent.futures import ThreadPoolExecutor

ORIGINAL=("795ad8e306314420bcdf122aa1f988ca008cf1360b34a767742daad5c772ba4f",193596,163)
SUPPLEMENT=("619051d20f1b7eb000e5ce7b5c3ae72f425b484eec9ac409e112eeae0745148c",261427,15)
RUNTIMES=(("py312","/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3.12"),
          ("py313","/usr/bin/python3.13"))
LOCALES=(("c","C"),("utf8","C.UTF-8"))
TIMEZONES=(("utc","UTC"),("chicago","America/Chicago"))
PACKS=(
 ("E02","Pocket-Lattice-E02-source.zip","8bb62715d75ef2327ab2d6149545036e426fac139d4a2765a96cf6a5e873006f",30114,14,
  "portable_lattice.l01.e02.test_quality_handoff","portable_lattice.l01.e02.quality_handoff","portable_lattice/l01/e02/example.json","portable_lattice/l01/e02/example.expected.json",11),
 ("E03","Pocket-Lattice-E03-source.zip","009260b5b3bc06aa3375edf675f69fa7da97f88d7660ccce891b92ab1fc7896a",22092,12,
  "portable_lattice.l03.e03.test_temporal_coverage","portable_lattice.l03.e03.temporal_coverage","portable_lattice/l03/e03/example.json","portable_lattice/l03/e03/example.expected.json",9),
 ("E04","Pocket-Lattice-E04-source.zip","15c35e98138ef5f42c8cf2f3011f974e0e25cda3e8e46c6f1b76ee7e59e9283e",43612,10,
  "portable_lattice.l02.e04.test_pipeline","portable_lattice.l02.e04.pipeline","portable_lattice/l02/e04/example.json","portable_lattice/l02/e04/example.expected.json",9),
 ("E05","Pocket-Lattice-E05-source.zip","9434ff17627d147445f5641fcda49ac01eb76ef753d943e37607c5e0620fc062",60218,11,
  "portable_lattice.l11.e05.test_workflow","portable_lattice.l11.e05.workflow","portable_lattice/l11/e05/example.json","portable_lattice/l11/e05/example.expected.json",6),
 ("E06","Pocket-Lattice-E06-source.zip","f7a3865e9fc71b4b0346362d46c8727c55e8954735fd76b35d9d78ab3a8a49d0",19400,11,
  "portable_lattice.l17.e06.test_provenance_claims","portable_lattice.l17.e06.provenance_claims","portable_lattice/l17/e06/example.json","portable_lattice/l17/e06/example.expected.json",14),
 ("L15-B","Pocket-Lattice-L15-B-parity-source.zip","54bb1c567ea1f241d5b9755b532cbcb297596ed814fea7f363c13b6caf3b0040",50897,11,
  "evidence.lattice.l15.test_parity","evidence.lattice.l15.parity_witness",None,"evidence/lattice/l15/parity.expected.json",9),
)
PROBE="""import datetime,json,locale,os,platform,sys,time
initial=locale.setlocale(locale.LC_ALL,None)
ctype=locale.setlocale(locale.LC_CTYPE,None)
preferred=locale.getpreferredencoding(False)
configured=locale.setlocale(locale.LC_ALL,"")
time.tzset()
print(json.dumps({"version":sys.version,"executable":sys.executable,"implementation":platform.python_implementation(),"system":platform.system(),"release":platform.release(),"machine":platform.machine(),"distribution":platform.freedesktop_os_release().get("PRETTY_NAME"),"locale_initial":initial,"ctype_initial":ctype,"locale_from_environment":configured,"preferred_encoding":preferred,"utf8_mode":sys.flags.utf8_mode,"filesystem_encoding":sys.getfilesystemencoding(),"stdout_encoding":sys.stdout.encoding,"tzname":list(time.tzname),"january_utc_epoch_local":datetime.datetime.fromtimestamp(1735689600).isoformat(),"july_utc_epoch_local":datetime.datetime.fromtimestamp(1751328000).isoformat(),"environment":{k:os.environ.get(k) for k in ("LANG","LC_ALL","TZ","PATH")}},sort_keys=True))
"""


def sha(raw):return hashlib.sha256(raw).hexdigest()


def verify_bytes(raw,spec):
    expected,size,count=spec
    if len(raw)!=size or sha(raw)!=expected:raise ValueError("archive SHA/size mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        if len(infos)!=count or sum(i.file_size for i in infos)>2*1024*1024:
            raise ValueError("archive inventory/expanded size mismatch")
        names=set();folded=set()
        for i in infos:
            name=i.filename;parts=PurePosixPath(name).parts
            if (not parts or name!="/".join(parts) or i.orig_filename!=name or
                any(p in (".","..") or re.fullmatch(r"[A-Za-z0-9_.-]+",p) is None for p in parts) or
                stat.S_IFMT(i.external_attr>>16)!=stat.S_IFREG or i.flag_bits&1 or
                name in names or name.casefold() in folded):
                raise ValueError("unsafe archive member")
            names.add(name);folded.add(name.casefold())
        if z.testzip() is not None:raise ValueError("archive CRC mismatch")
        return {i.filename:z.read(i) for i in infos}


def extract(raw,spec,dest):
    files=verify_bytes(raw,spec)
    dest.mkdir()
    for name,data in files.items():
        p=dest.joinpath(*PurePosixPath(name).parts);p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f:f.write(data)
        if p.read_bytes()!=data:raise ValueError("extraction readback mismatch")
    return files


def invoke(exe,args,cwd,env,stdin=b"",timeout=240):
    try:
        p=subprocess.run([exe,*args],cwd=cwd,env=env,input=stdin,capture_output=True,
                         check=False,timeout=timeout)
        return p.returncode,p.stdout,p.stderr
    except subprocess.TimeoutExpired as exc:
        return 124,exc.stdout or b"",exc.stderr or b"TIMEOUT"


def sanitized(raw,root):
    text=raw.decode("utf-8","replace").replace(str(root),"<fresh-cell>")
    return re.sub(r"/tmp/l20-b-[^/\s'\"]+", "<fresh-inner>",text)


def receipt(run,expected,artifact,root):
    code,out,err=run
    artifact.write_bytes(out if code==0 else sanitized(out,root).encode("utf-8"))
    try:
        actual_obj=json.loads(out)
        semantic=actual_obj==json.loads(expected)
    except (ValueError,UnicodeError):
        actual_obj=None;semantic=False
    return {"exit_code":code,"stdout_sha256":sha(out),"stderr_sha256":sha(err),
            "expected_stdout_sha256":sha(expected),"exact_receipt":code==0 and not err and out==expected,
            "semantic_receipt_equal":code==0 and not err and semantic,
            "stdout_bytes":len(out),"stderr":sanitized(err,root),"parsed_receipt":actual_obj}


def test_result(run,expected,root):
    code,out,err=run
    combined=out+err
    matches=re.findall(rb"^Ran ([0-9]+) tests? in ",combined,flags=re.MULTILINE)
    n=int(matches[0]) if len(matches)==1 else None
    return {"exit_code":code,"observed_methods":n,"expected_methods":expected,
            "passed":code==0 and n==expected and combined.rstrip().endswith(b"OK"),
            "stdout_sha256":sha(out),"stderr_sha256":sha(err),
            "transcript":sanitized(combined,root)}


def probe(exe,flags,cwd,env):
    code,out,err=invoke(exe,[*flags,"-c",PROBE],cwd,env)
    if code or err:raise RuntimeError("runtime probe failed: "+err.decode("utf-8","replace"))
    return json.loads(out)


def cell(spec,raw_a,raw_b,out):
    (rid,exe),(lid,lang),(tid,tz)=spec
    ident=f"{rid}-{lid}-{tid}"
    env={"PATH":"/usr/bin:/bin","LC_ALL":lang,"LANG":lang,"TZ":tz}
    with tempfile.TemporaryDirectory(prefix="l20-d-"+ident+"-") as tmp:
        root=Path(tmp)
        a=root/"original";b=root/"supplement"
        af=extract(raw_a,ORIGINAL,a);bf=extract(raw_b,SUPPLEMENT,b)
        for line in bf["SHA256SUMS"].decode("utf-8").splitlines():
            h,n=line.split("  ",1)
            if n not in bf or sha(bf[n])!=h:raise ValueError("supplement SHA256SUMS mismatch")
        outer=probe(exe,["-I","-B"],root,env)
        child=probe(exe,["-B","-E","-s"],root,env)
        # Original B's fixed component launcher admits PATH/SYSTEMROOT/WINDIR/TMP/TEMP only.
        # This Linux matrix passes PATH only; record actual fallback locale/TZ separately.
        fallback=probe(exe,["-E","-s","-B"],root,{"PATH":env["PATH"]})
        ar=receipt(invoke(exe,["-I","-B","portable_lattice/l20/verify.py"],a,env),
                   af["portable_lattice/l20/VERIFICATION.json"],out/(ident+"-original.stdout.json"),root)
        br=receipt(invoke(exe,["-I","-B","verify_supplement.py"],b,env),
                   bf["replay.expected.json"],out/(ident+"-supplement.stdout.json"),root)
        regression=test_result(invoke(exe,["-B","-m","unittest","-v","test_followup"],b,env),4,root)
        direct=[]
        for name,archive,h,size,count,test,cli,src,expected,methods in PACKS:
            dest=root/("direct-"+name)
            inner=extract(bf["archives/"+archive],(h,size,count),dest)
            test_replay=test_result(invoke(exe,["-E","-s","-B","-m","unittest","-v",test],dest,env),methods,root)
            code,stdout,stderr=invoke(exe,["-E","-s","-B","-m",cli],dest,env,inner[src] if src else b"")
            direct.append({"pack":name,"source_zip_sha256":h,"tests":test_replay,
                           "cli":{"exit_code":code,"actual_sha256":sha(stdout),
                                  "expected_sha256":sha(inner[expected]),"exact_match":code==0 and not stderr and stdout==inner[expected],
                                  "stderr":sanitized(stderr,root)}})
        return {"cell":ident,"environment":env,"runtime_outer_probe":outer,
                "runtime_inherited_child_probe":child,"supplement_stripped_child_probe":fallback,
                "original":ar,"supplement":br,"supplement_regression":regression,
                "supplement_direct_matrix_replay":direct}


def main():
    if len(sys.argv)!=4:
        raise SystemExit("usage: run_matrix.py EXACT_L20_ZIP EXACT_L20_B_ZIP NEW_EVIDENCE_DIRECTORY")
    pa,pb,out=map(Path,sys.argv[1:])
    raw_a=pa.read_bytes();raw_b=pb.read_bytes()
    verify_bytes(raw_a,ORIGINAL);verify_bytes(raw_b,SUPPLEMENT)
    out.mkdir()
    specs=[(r,l,t) for r in RUNTIMES for l in LOCALES for t in TIMEZONES]
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(cell,s,raw_a,raw_b,out) for s in specs]
        cells=[]
        for f in futures:
            result=f.result();cells.append(result)
            print(result["cell"],"A",result["original"]["exit_code"],"B",result["supplement"]["exit_code"],
                  "B-reg",result["supplement_regression"]["passed"],"direct",sum(x["tests"]["passed"] and x["cli"]["exact_match"] for x in result["supplement_direct_matrix_replay"]),flush=True)
    counts={"cells":len(cells),"original_exact":sum(c["original"]["exact_receipt"] for c in cells),
            "original_semantic":sum(c["original"]["semantic_receipt_equal"] for c in cells),
            "supplement_exact":sum(c["supplement"]["exact_receipt"] for c in cells),
            "regression_passed":sum(c["supplement_regression"]["passed"] for c in cells),
            "direct_component_suite_passed":sum(p["tests"]["passed"] for c in cells for p in c["supplement_direct_matrix_replay"]),
            "direct_component_fixture_matches":sum(p["cli"]["exact_match"] for c in cells for p in c["supplement_direct_matrix_replay"])}
    counts["original_successful_method_executions"]=sum(c["original"]["parsed_receipt"]["tests"] for c in cells if c["original"]["exact_receipt"])
    counts["original_successful_fixture_executions"]=sum(c["original"]["parsed_receipt"]["fixtures"] for c in cells if c["original"]["exact_receipt"])
    counts["supplement_stripped_env_successful_method_executions"]=sum(c["supplement"]["parsed_receipt"]["test_methods"] for c in cells if c["supplement"]["exact_receipt"])
    counts["supplement_stripped_env_successful_fixture_executions"]=sum(c["supplement"]["parsed_receipt"]["exact_cli_matches"] for c in cells if c["supplement"]["exact_receipt"])
    counts["supplement_regression_successful_method_executions"]=sum(c["supplement_regression"]["observed_methods"] for c in cells if c["supplement_regression"]["passed"])
    counts["supplement_direct_successful_method_executions"]=sum(p["tests"]["observed_methods"] for c in cells for p in c["supplement_direct_matrix_replay"] if p["tests"]["passed"])
    result={"schema":"pocket.lattice.l20-d.portability_matrix.v1","claim_comment":8244551223,
            "sources":{"original":{"sha256":ORIGINAL[0],"bytes":ORIGINAL[1],"members":ORIGINAL[2]},
                       "supplement":{"sha256":SUPPLEMENT[0],"bytes":SUPPLEMENT[1],"members":SUPPLEMENT[2]}},
            "scope":"Linux preinstalled Python 3.12/3.13 × C/C.UTF-8 × UTC/America/Chicago; fixed synthetic source archives only",
            "counts":counts,"cells":cells}
    (out/"matrix.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps(counts,sort_keys=True))
    return 0 if (counts["original_exact"]==counts["supplement_exact"]==counts["regression_passed"]==8 and
                 counts["direct_component_suite_passed"]==counts["direct_component_fixture_matches"]==48) else 2

if __name__=="__main__":raise SystemExit(main())
