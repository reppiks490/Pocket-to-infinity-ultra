"""Static exact-source review then fixed prior L01 native schema continuity replay."""
import ast,hashlib,json,os,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE/'reviewed-native';ORIGINAL=HERE/'reviewed-original/schema_drift.py'
def sha(b):return hashlib.sha256(b).hexdigest()
def static():
    p=json.loads((HERE/'SOURCE_PINS.json').read_bytes())
    assert len(p)==41 and set(p)=={q.name for q in ROOT.iterdir()} and p['native_data.py']['git_blob']=='be5e9ecabf66bd17cb79a64ff37ee995d3bd85f6'
    assert ORIGINAL.read_bytes()==(ROOT/'schema_drift.py').read_bytes() and p['schema_drift.py']['git_blob']=='637cd53be2955e5653a6d3f0901ca27e882a9da5'
    allowed={'argparse','hashlib','json','pathlib','sys','re','fractions','math','collections','datetime','xml','decimal','html','csv','io','calendar'}
    review={}
    for n,d in p.items():
        q=ROOT/n;assert q.is_file() and not q.is_symlink();b=q.read_bytes()
        assert sha(b)==d['sha256'] and len(b)==d['bytes'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==d['git_blob']
        a=ast.parse(b);names=[]
        for node in ast.walk(a):
            if isinstance(node,ast.Import):names.extend(x.name.split('.')[0] for x in node.names)
            elif isinstance(node,ast.ImportFrom):assert node.level==0;names.append(node.module.split('.')[0])
            elif isinstance(node,ast.Call) and isinstance(node.func,ast.Name):assert node.func.id not in {'eval','exec','compile','__import__','open'}
        assert set(names)<=allowed|({x.removesuffix('.py') for x in p if x!='native_data.py'} if n=='native_data.py' else set())
        review[n]=dict(imports=sorted(set(names)),top_level=[type(n).__name__ for n in a.body])
    wrapper=ast.parse((ROOT/'native_data.py').read_bytes());pins=next(ast.literal_eval(n.value) for n in wrapper.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='PINS')
    assert pins=={n:v['sha256'] for n,v in p.items() if n!='native_data.py'}
    ops=next(n.value for n in wrapper.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='OPS');assert isinstance(ops,ast.Dict) and len(ops.keys)==44
    return review
def main():
    review=static();env={k:os.environ[k] for k in ('PATH','SYSTEMROOT','WINDIR','TMP','TEMP') if k in os.environ}
    r=subprocess.run([sys.executable,'-I','-B',str(HERE/'verify_native_schema.py'),str(ROOT),str(ORIGINAL)],capture_output=True,cwd=HERE,timeout=180,env=env)
    assert r.returncode==0 and not r.stderr,r.stderr
    current=json.loads(r.stdout);prior=json.loads((HERE/'PRIOR_RECEIPT.json').read_bytes())
    assert current['cases']==prior['cases'] and current['counts']==prior['counts']
    assert current['counts']==dict(fixed=16,generated=128,negative=26,native_cli_invocations=170,passed=170,failed=0)
    assert review==static()
    return dict(schema='pocket.lattice.l01.native-v9-continuity.v1',claim=8251636352,main='64cee0bbf864a68bc83098841e2e5c7b6b606d55',wrapper_blob='be5e9ecabf66bd17cb79a64ff37ee995d3bd85f6',original_ref='ac1e6ed46b446bd348b9f5e2b487b874c7767b9c',prior_archive_sha256='7110bc081f22fc7da60491ac3c2ad1d8bf87965c3727793d1e0986af44ebfe11',prior_receipt_sha256=sha((HERE/'PRIOR_RECEIPT.json').read_bytes()),static_review=review,source_closure=41,static_descriptor_count=44,unique_method_credit=0,unique_fixture_credit=0,recorded_case_equality=True,current_harness_receipt=current,scope='fixed local data.observed_schema_drift synthetic CLI only; no MCP, other routes, real data, host/provider or deployment')
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
