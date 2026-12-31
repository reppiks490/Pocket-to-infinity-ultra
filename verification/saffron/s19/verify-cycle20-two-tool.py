from pathlib import Path
import hashlib,json,sys,subprocess
root=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
m=(root/'manifest.json').read_bytes()
assert sha(m)=='d5295de403d1a5cfe004158462182bf0c17fbab8143f3dc271f0833ed9c6d2ea','manifest checksum mismatch'
a=json.loads(m)
for x in a['files']:assert sha((root/x['local']).read_bytes())==x['sha256'],x['local']
def run(args,data=None):
    p=subprocess.run(args,cwd=root,input=data,capture_output=True)
    assert p.returncode==0,p.stderr.decode(errors='replace')
    return p.stdout,p.stderr
_,err=run([sys.executable,'-m','unittest','-v','test_rational.py','test_roundtrip.py'])
assert b'Ran 14 tests' in err and b'OK' in err
for tool,inp,out in [('rational_influence.py','rational-example-input.json','rational-example-output.json'),('roundtrip_csv.py','example-input.json','example-output.csv')]:
    result,_=run([sys.executable,tool],(root/inp).read_bytes())
    assert result==(root/out).read_bytes(),tool
stages=[([sys.executable,'verify-actual-unicode-gate.py','.'],'actual-unicode-gate-receipt.json'),([sys.executable,'verify-rational-rate-report.py','.'],'rational-rate-report-receipt.json'),([sys.executable,'verify-rational-rate-style.py','rational-rate-report.html'],'rational-rate-style-receipt.json'),([sys.executable,'verify-style-static-mobile.py','rational-rate-styled.html'],'style-static-mobile-receipt.json'),(['node','rational-rate-oracle.mjs','rational-rate-report-receipt.json'],'rational-rate-oracle-receipt.json')]
for cmd,expected in stages:
    result,_=run(cmd)
    assert result==(root/expected).read_bytes(),expected
for x in a['files']:assert sha((root/x['local']).read_bytes())==x['sha256'],x['local']
print(json.dumps({'verified_source_entries':len(a['files']),'unit_methods':14,'exact_examples':2,'exact_replay_stages':len(stages),'manifest_sha256':sha(m)},sort_keys=True))
