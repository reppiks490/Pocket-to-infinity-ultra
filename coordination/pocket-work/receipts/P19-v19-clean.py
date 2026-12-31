"""Rebuild exact staged native v19 ZIP only from reviewed flat source, clean replay."""
import pathlib,hashlib,zipfile,tempfile,subprocess,json,sys,concurrent.futures
source=pathlib.Path(sys.argv[1]);files=sorted(p.name for p in source.iterdir() if p.is_file())
assert len(files)==107 and set(files)=={x.split("  ",1)[1] for x in (source/"SHA256SUMS").read_text().splitlines()}|{"SHA256SUMS"}
with tempfile.TemporaryDirectory() as d:
    root=pathlib.Path(d);z=root/"native-kit.zip";clean=root/"clean";clean.mkdir()
    with zipfile.ZipFile(z,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as arc:
        for n in files:
            assert pathlib.Path(n).name==n and not (source/n).is_symlink()
            m=zipfile.ZipInfo(n,date_time=(2026,1,1,0,0,0));m.external_attr=0o100644<<16;m.compress_type=zipfile.ZIP_DEFLATED
            arc.writestr(m,(source/n).read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    sha=hashlib.sha256(z.read_bytes()).hexdigest()
    assert sha=="1fc43b7b24972254678ed4ddbc6466c30b218443a209586b066be0c6e605a48e" and z.stat().st_size==189871
    with zipfile.ZipFile(z) as a:
        assert a.testzip() is None and sorted(a.namelist())==files
        for name in files:
            data=a.read(name);assert data==(source/name).read_bytes();(clean/name).write_bytes(data)
    for row in (clean/"SHA256SUMS").read_text().splitlines():
        h,n=row.split("  ",1);assert hashlib.sha256((clean/n).read_bytes()).hexdigest()==h
    methods=json.loads(subprocess.check_output([sys.executable,"-I","-B",str(clean/"native_data.py"),"list"],cwd=clean));assert len(methods)==len({x["name"] for x in methods})==80
    def run(p):
        a=subprocess.run([sys.executable,"-B",str(p)],cwd=clean,text=True,capture_output=True,timeout=180)
        assert a.returncode==0,(p.name,a.stderr[-1000:]);return p.name,json.loads(a.stdout)
    scripts=sorted(clean.glob("verify_*.py"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool: results=dict(pool.map(run,scripts))
    assert len(results)==19
    pos=sum(x.get("positive_transport_calls",x.get("cli_mcp_positive_cases",0)) for x in results.values())
    neg=sum(x.get("refusals",x.get("negative_cases",0)) for x in results.values())
    assert (pos,neg)==(428,313),(pos,neg)
    unit=subprocess.run([sys.executable,"-B","-m","unittest","test_paired","test_evidence","test_roadmap","test_model"],cwd=clean,text=True,capture_output=True,timeout=120);assert unit.returncode==0 and "Ran 36 tests" in unit.stderr
    print(json.dumps({"source":"e4f65bcca2fcf5bfb1add9b46f44df20507cdfdc","zip_sha256":sha,"zip_bytes":z.stat().st_size,"source_members":len(files),"checksum_entries":len(files)-1,"fixed_methods":80,"suite_count":len(results),"positive_calls":pos,"expected_refusals":neg,"study_unit_tests":36,"scope":"Clean-directory reproduction of exact reviewed source and staged ZIP; no installed host or public deployment claim."},indent=2))
