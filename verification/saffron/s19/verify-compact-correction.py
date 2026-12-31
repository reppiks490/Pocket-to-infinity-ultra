from pathlib import Path
import hashlib,json,subprocess,sys
def sha(x):return hashlib.sha256(x).hexdigest()
root=Path(__file__).resolve().parent
m=(root/'manifest.json').read_bytes()
assert sha(m)=='52f4413495a2b768db440b0693abed0e1305d6cf4137f4f54c841978222de03d','manifest checksum mismatch'
a=json.loads(m)
for x in a['files']:
    assert sha((root/x['local']).read_bytes())==x['sha256'],x['local']
def run(args,raw=None):
    r=subprocess.run(args,cwd=root,input=raw,capture_output=True)
    assert r.returncode==0,r.stderr.decode(errors='replace')
    return r.stdout,r.stderr
_,unit=run([sys.executable,'-m','unittest','-v','test_compactor.py'])
assert b'Ran 12 tests' in unit and b'OK' in unit
sample,_=run([sys.executable,'compact_coverage.py'],(root/'example-input.json').read_bytes())
assert sample==(root/'example-output.json').read_bytes()
comp,_=run([sys.executable,'verify-literal-coverage.py','.'])
assert comp==(root/'literal-coverage-correction-receipt.json').read_bytes()
assert sha((root/'literal-coverage-worksheet.csv').read_bytes())=='6991147c534054fe917e249cf4e282e50c8ad848096169ef52f6ec0d8c93b732'
node,_=run(['node','literal-coverage-oracle.mjs','literal-coverage-correction-receipt.json'])
assert node==(root/'literal-coverage-oracle-receipt.json').read_bytes()
print(json.dumps({'verified_files':len(a['files']),'unit_tests':12,'sample_exact':True,'python_composition_exact':True,'node_oracle_exact':True,'worksheet_exact':True,'manifest_sha256':sha(m)},sort_keys=True))
