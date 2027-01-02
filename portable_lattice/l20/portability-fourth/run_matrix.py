"""L20-K fixed fourth-cycle portability evidence. No shell or manifest dispatch."""
import hashlib,io,itertools,json,os,re,stat,subprocess,sys,tempfile,zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor,as_completed
ROOT=Path(__file__).resolve().parent
RUNTIMES=(("py312","/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3.12","3.12.16"),("py313","/usr/bin/python3.13","3.13.5"))
NODE="/opt/codex/runtimes/codex-primary-runtime/dependencies/node/bin/node"
LOCALES=("C","C.UTF-8")
ZONES=("UTC","America/Chicago")
sha=lambda b:hashlib.sha256(b).hexdigest()
def canon(v):return json.dumps(v,sort_keys=True,ensure_ascii=True,separators=(",",":"),allow_nan=False).encode("ascii")
def source_index():
    raw=(ROOT/"SOURCE_INDEX.json").read_bytes()
    if sha(raw)!=INDEX_PIN:raise ValueError("Index pin mismatch")
    return json.loads(raw)
def verified(raw,p):
    if len(raw)!=p["bytes"] or sha(raw)!=p["sha256"]:raise ValueError("Archive pin mismatch")
    files={};names=set()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        if len(infos)>512 or sum(i.file_size for i in infos)>8*1024*1024:raise ValueError("Archive bound")
        for i in infos:
            n=i.filename
            if (i.orig_filename!=n or not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*",n) or any(x in (".","..") for x in n.split("/")) or len(n)>240 or i.flag_bits&1 or stat.S_IFMT(i.external_attr>>16)!=stat.S_IFREG or i.file_size>2*1024*1024 or n.casefold() in names):raise ValueError("Unsafe archive member")
            names.add(n.casefold());files[n]=z.read(i)
    if {n:{"bytes":len(b),"sha256":sha(b)} for n,b in files.items()}!=p["members"]:raise ValueError("Member pin mismatch")
    return files
def extract(files,d):
    for n,b in files.items():
        f=d/n;f.parent.mkdir(parents=True,exist_ok=True)
        with f.open("xb") as out:out.write(b)
        if f.read_bytes()!=b:raise ValueError("Extraction mismatch")
def env_for(exe,locale,zone,d):
    return {"PATH":os.pathsep.join([str(Path(NODE).parent),str(Path(exe).parent),os.defpath]),"LC_ALL":locale,"LANG":locale,"TZ":zone,"PYTHONDONTWRITEBYTECODE":"1","PYTHONPATH":str(d.resolve())}
def run(exe,kind,args,d,env,data=None):
    try:
        p=subprocess.run([exe if kind=="python" else NODE,*args],cwd=d,env=env,input=data,capture_output=True,timeout=300)
        return p.returncode,p.stdout,p.stderr
    except subprocess.TimeoutExpired as e:return 124,e.stdout or b"",e.stderr or b"TIMEOUT"
    except OSError:return 125,b"",b"EXECUTABLE_UNAVAILABLE"
def sanitized(raw,d):
    return raw.decode("utf-8","replace").replace(str(d),"<fresh-extraction>")
def result_test(exe,s,d,env):
    rc,out,err=run(exe,s["test_kind"],s["test_args"],d,env)
    combined=out+err
    regex=rb"^Ran (\d+) tests? in " if s["test_kind"]=="python" else rb"^# tests (\d+)"
    m=re.findall(regex,combined,re.MULTILINE);count=int(m[0]) if len(m)==1 else None
    ok=rc==0 and count==s["methods"] and (combined.rstrip().endswith(b"OK") if s["test_kind"]=="python" else bool(re.search(rb"^# fail 0$",combined,re.MULTILINE)))
    return {"exit_code":rc,"observed_methods":count,"expected_methods":s["methods"],"passed":ok,"stdout_sha256":sha(out),"stderr_sha256":sha(err),"transcript":sanitized(combined,d)}
def fixture(exe,s,d,env,files):
    kind,args,src,expected=s
    rc,out,err=run(exe,kind,args,d,env,files[src])
    exact=rc==0 and not err and out==files[expected]
    r={"input":src,"expected":expected,"exit_code":rc,"exact_match":exact,"input_sha256":sha(files[src]),"expected_sha256":sha(files[expected]),"actual_sha256":sha(out),"stderr_sha256":sha(err),"stdout_bytes":len(out)}
    if not exact:r.update(stderr=sanitized(err,d),actual_stdout_excerpt=sanitized(out[:512],d))
    return r
PROBE="import datetime,json,locale,platform,sys,time,shutil,subprocess; locale.setlocale(locale.LC_ALL,''); time.tzset(); print(json.dumps({'python':platform.python_version(),'locale':locale.setlocale(locale.LC_CTYPE,None),'tz':list(time.tzname),'january':datetime.datetime.fromtimestamp(1735689600).isoformat(),'july':datetime.datetime.fromtimestamp(1751328000).isoformat(),'utf8_mode':sys.flags.utf8_mode,'filesystem_encoding':sys.getfilesystemencoding(),'python3_on_path':subprocess.check_output(['python3','--version'],text=True).strip(),'node_on_path':subprocess.check_output(['node','--version'],text=True).strip()}))"
def cell(spec,packs,work,results):
    (rid,exe,version),locale,zone=spec
    ident=rid+"-"+("c" if locale=="C" else "utf8")+"-"+("utc" if zone=="UTC" else "chicago")
    root=work/ident;root.mkdir();env=env_for(exe,locale,zone,root)
    rc,out,err=run(exe,"python",["-B","-E","-s","-c",PROBE],root,env)
    probe=json.loads(out) if rc==0 else {"error":sanitized(err,root),"exit":rc}
    row={"cell":ident,"requested_locale":locale,"requested_timezone":zone,"runtime_probe":probe,"probe_passed":rc==0 and probe.get("python")==version and probe.get("python3_on_path")=="Python "+version and probe.get("node_on_path")=="v24.24.0","packs":[]}
    for p,files in packs:
        s=next(x for x in FIXED if x["id"]==p["id"]);d=root/p["id"];d.mkdir();extract(files,d);env=env_for(exe,locale,zone,d)
        test=result_test(exe,s,d,env);fixtures=[fixture(exe,x,d,env,files) for x in s["fixtures"]]
        row["packs"].append({"id":p["id"],"source_sha256":p["sha256"],"tests":test,"fixtures":fixtures})
        print(ident,p["id"],"PASS" if test["passed"] and all(f["exact_match"] for f in fixtures) else "FAIL",flush=True)
    (results/(ident+".json")).write_bytes(canon(row)+b"\n")
    return row
def parity(extra,packs,work):
    # These two reviewed parity drivers pin their own child locale/timezone; run once per Python.
    rows=[]
    for rid,exe,version in RUNTIMES:
        for p,files in packs:
            s=next(x for x in FIXED if x["id"]==p["id"])
            if "parity" not in s:continue
            src,exp,expected_count=s["parity"];d=work/(rid+"-parity-"+p["id"]);d.mkdir();extract(files,d)
            rc,out,err=run(exe,"python",["-I","-B",src],d,env_for(exe,"C.UTF-8","UTC",d))
            exact=out==files[exp];actual=None;expected=json.loads(files[exp]);same_except_runtime=False;passed=False;counts={}
            if rc==0 and not err:
                try:
                    actual=json.loads(out);counts=actual["counts"];a=dict(actual);b=dict(expected)
                    a.pop("python_runtime",None);b.pop("python_runtime",None)
                    same_except_runtime=a==b and actual.get("python_runtime")==version
                    passed=counts.get("passed")==expected_count and counts.get("failed")==0 and same_except_runtime
                except (ValueError,KeyError,TypeError):pass
            rows.append({"runtime":rid,"id":p["id"],"source_sha256":p["sha256"],"exit_code":rc,"expected_sha256":sha(files[exp]),"actual_sha256":sha(out),"exact_receipt_match":exact,"same_except_explicit_python_runtime":same_except_runtime,"counts":counts,"passed":passed,"stderr":sanitized(err,d),"actual_receipt":actual})
            print(rid,"PARITY",p["id"],"PASS" if passed else "FAIL",flush=True)
    return rows
def main():
    if len(sys.argv)!=4:raise SystemExit("usage: run_matrix.py EXACT_ARCHIVES_DIRECTORY NEW_WORK_DIRECTORY NEW_RESULTS_DIRECTORY")
    folder,work,results=map(Path,sys.argv[1:]);work.mkdir();results.mkdir()
    packs=[]
    for p in source_index():
        raw=(folder/p["name"]).read_bytes();packs.append((p,verified(raw,p)))
    if len(packs)!=20:raise ValueError("Fourth scope mismatch")
    specs=list(itertools.product(RUNTIMES,LOCALES,ZONES))
    rows=[]
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs=[pool.submit(cell,s,packs,work,results) for s in specs]
        for f in as_completed(jobs):rows.append(f.result())
    extra=parity(None,packs,work)
    summary={"scope":"fourth-cycle reviewed exact sources; repeated runtime/locale/TZ execution, not unique new tests","cells":sorted(rows,key=lambda x:x["cell"]),"separate_parity_receipts":extra}
    (results/"matrix.json").write_bytes(canon(summary)+b"\n")
INDEX_PIN='039aff1bcad3fe40b599d885f1cd9e6d1970168c118e70d5fbd0fa1fbd6cfd02'
FIXED=({'id': 'L03-C', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', 'discover', '-s', 'portable_lattice/l03/js-coverage', '-p', 'test_parity.py', '-v'], 'methods': 6, 'fixtures': [('node', ['portable_lattice/l03/js-coverage/cli.mjs'], 'portable_lattice/l03/js-coverage/example.json', 'portable_lattice/l03/js-coverage/example.expected.json')]}, {'id': 'L09-C', 'test_kind': 'node', 'test_args': ['--test', '--test-reporter=tap', 'portable_lattice/l09/js-capacity/test_capacity.mjs'], 'methods': 6, 'fixtures': [('node', ['portable_lattice/l09/js-capacity/cli.mjs'], 'portable_lattice/l09/js-capacity/example.json', 'portable_lattice/l09/js-capacity/example.expected.json')]}, {'id': 'L10-C', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', 'discover', '-s', 'portable_lattice/l10/js-bounds', '-p', 'test_js_bounds.py', '-v'], 'methods': 5, 'fixtures': [('node', ['portable_lattice/l10/js-bounds/cli.mjs'], 'portable_lattice/l10/js-bounds/example.json', 'portable_lattice/l10/js-bounds/example.expected.json')]}, {'id': 'E07', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', 'discover', '-s', 'portable_lattice/l02/e07', '-p', 'test_custody_replay.py', '-v'], 'methods': 6, 'fixtures': [('python', ['-B', '-E', '-s', '-m', 'portable_lattice.l02.e07.custody_replay'], 'portable_lattice/l02/e07/example.json', 'portable_lattice/l02/e07/example.expected.json'), ('python', ['-B', '-E', '-s', '-m', 'portable_lattice.l02.e07.custody_replay'], 'portable_lattice/l02/e07/example.strict.json', 'portable_lattice/l02/e07/example.strict.expected.json')]}, {'id': 'L04-C', 'test_kind': 'node', 'test_args': ['--test', '--test-reporter=tap', 'portable_lattice/l04/js-timeline/test_timeline.mjs'], 'methods': 7, 'fixtures': [('node', ['portable_lattice/l04/js-timeline/cli.mjs'], 'portable_lattice/l04/js-timeline/example.json', 'portable_lattice/l04/js-timeline/example.expected.json')]}, {'id': 'E08', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', '-v', 'portable_lattice.l05.e08.test_pipeline'], 'methods': 10, 'fixtures': [('python', ['-B', '-E', '-s', '-m', 'portable_lattice.l05.e08.pipeline'], 'portable_lattice/l05/e08/example.json', 'portable_lattice/l05/e08/example.expected.json')]}, {'id': 'L06-C', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', 'discover', '-s', 'portable_lattice/l06/js-strata', '-p', 'test_js_strata.py', '-v'], 'methods': 5, 'fixtures': [('node', ['portable_lattice/l06/js-strata/cli.mjs'], 'portable_lattice/l06/js-strata/example.json', 'portable_lattice/l06/js-strata/example.expected.json')]}, {'id': 'E09', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', '-v', 'portable_lattice.l07.e09.test_crosswalk_impact'], 'methods': 16, 'fixtures': [('python', ['-B', '-E', '-s', '-m', 'portable_lattice.l07.e09.crosswalk_impact'], 'portable_lattice/l07/e09/example.json', 'portable_lattice/l07/e09/example.expected.json')]}, {'id': 'L09-D', 'test_kind': 'python', 'test_args': ['-B', '-s', 'portable_lattice/l09/variable-capacity/test_variable.py'], 'methods': 5, 'fixtures': [('python', ['-B', '-s', 'portable_lattice/l09/variable-capacity/variable.py'], 'portable_lattice/l09/variable-capacity/example.json', 'portable_lattice/l09/variable-capacity/example.expected.json')]}, {'id': 'E10', 'test_kind': 'python', 'test_args': ['-B', '-s', 'portable_lattice/l10/wave-bounds/test_wave_bounds.py'], 'methods': 9, 'fixtures': [('python', ['-B', '-s', 'portable_lattice/l10/wave-bounds/wave_bounds.py'], 'portable_lattice/l10/wave-bounds/example.json', 'portable_lattice/l10/wave-bounds/example.expected.json')]}, {'id': 'L08-C', 'test_kind': 'node', 'test_args': ['--test', '--test-reporter=tap', 'portable_lattice/l08/js-compose/test_compose.mjs'], 'methods': 7, 'fixtures': [('node', ['portable_lattice/l08/js-compose/cli.mjs'], 'portable_lattice/l08/js-compose/example.json', 'portable_lattice/l08/js-compose/example.expected.json')]}, {'id': 'L11-C', 'test_kind': 'node', 'test_args': ['--test', '--test-reporter=tap', 'portable_lattice/l11/js-stability/test_stability.mjs'], 'methods': 9, 'fixtures': [('node', ['portable_lattice/l11/js-stability/cli.mjs'], 'portable_lattice/l11/js-stability/example.json', 'portable_lattice/l11/js-stability/example.expected.json')], 'parity': ('portable_lattice/l11/js-stability/parity_witness.py', 'portable_lattice/l11/js-stability/parity.expected.json', 160)}, {'id': 'L12-C', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', 'discover', '-s', 'portable_lattice/l12/js-balanced', '-p', 'test_js_balanced.py', '-v'], 'methods': 4, 'fixtures': [('node', ['portable_lattice/l12/js-balanced/cli.mjs'], 'portable_lattice/l12/js-balanced/example.json', 'portable_lattice/l12/js-balanced/example.expected.json')]}, {'id': 'E11', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', '-v', 'portable_lattice.l13.e11.test_chunk_dictionary'], 'methods': 17, 'fixtures': [('python', ['-B', '-E', '-s', '-m', 'portable_lattice.l13.e11.chunk_dictionary'], 'portable_lattice/l13/e11/example.json', 'portable_lattice/l13/e11/example.expected.json')]}, {'id': 'L14-C', 'test_kind': 'node', 'test_args': ['--test', '--test-reporter=tap', 'portable_lattice/l14/js-recovery/test_recovery.mjs'], 'methods': 7, 'fixtures': [('node', ['portable_lattice/l14/js-recovery/cli.mjs'], 'portable_lattice/l14/js-recovery/example.json', 'portable_lattice/l14/js-recovery/example.expected.json')]}, {'id': 'L15-D', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', 'discover', '-s', 'portable_lattice/l15/js-wildcard', '-p', 'test_parity.py', '-v'], 'methods': 5, 'fixtures': [('node', ['portable_lattice/l15/js-wildcard/cli.mjs'], 'portable_lattice/l15/js-wildcard/example.json', 'portable_lattice/l15/js-wildcard/example.expected.json')]}, {'id': 'L16-C', 'test_kind': 'python', 'test_args': ['-B', '-s', 'portable_lattice/l16/js-quarantine/test_js_quarantine.py'], 'methods': 4, 'fixtures': [('node', ['portable_lattice/l16/js-quarantine/cli.mjs'], 'portable_lattice/l16/js-quarantine/example.b64', 'portable_lattice/l16/js-quarantine/example.expected.json')]}, {'id': 'L18-C', 'test_kind': 'python', 'test_args': ['-B', '-E', '-s', '-m', 'unittest', 'discover', '-s', 'portable_lattice/l18/js-intervals', '-p', 'test_parity.py', '-v'], 'methods': 5, 'fixtures': [('node', ['portable_lattice/l18/js-intervals/cli.mjs'], 'portable_lattice/l18/js-intervals/example.json', 'portable_lattice/l18/js-intervals/example.expected.json')]}, {'id': 'E12', 'test_kind': 'python', 'test_args': ['-B', '-s', 'portable_lattice/l19/variable-report/test_report.py'], 'methods': 5, 'fixtures': [('python', ['-B', '-s', 'portable_lattice/l19/variable-report/report.py'], 'portable_lattice/l19/variable-report/example.json', 'portable_lattice/l19/variable-report/example.expected.json')]}, {'id': 'L17-C', 'test_kind': 'node', 'test_args': ['--test', '--test-reporter=tap', 'portable_lattice/l17/js-impact/test_impact.mjs'], 'methods': 9, 'fixtures': [('node', ['portable_lattice/l17/js-impact/cli.mjs'], 'portable_lattice/l17/js-impact/example.json', 'portable_lattice/l17/js-impact/example.expected.json')], 'parity': ('portable_lattice/l17/js-impact/parity_witness.py', 'portable_lattice/l17/js-impact/parity.expected.json', 171)})
if __name__=="__main__":main()

