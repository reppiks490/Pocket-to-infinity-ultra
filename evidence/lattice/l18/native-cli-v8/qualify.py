"""Fixed native v8 continuity replay, no additional route invocation."""
import ast,hashlib,json,os,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def static():
    lane='l08' if (HERE/'reviewed-native').is_dir() else 'l18'
    root=HERE/('reviewed-native' if lane=='l08' else 'native_data')
    p=json.loads((HERE/('source-pins.json' if lane=='l08' else 'SOURCE_PINS.json')).read_bytes())
    assert len(p)==39 and set(p)=={q.name for q in root.iterdir()} and p['native_data.py']['git_blob']=='cce25a34dc29b97a8abab03416de867aa5f4c27e'
    allowed={'argparse','hashlib','json','pathlib','sys','re','fractions','math','collections','datetime','xml','decimal','html','csv','io','calendar'}
    imports={}
    for n,d in p.items():
        q=root/n;assert q.is_file() and not q.is_symlink();b=q.read_bytes()
        assert sha(b)==d['sha256'] and len(b)==d['bytes'] and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==d['git_blob']
        a=ast.parse(b);names=[]
        for node in ast.walk(a):
            if isinstance(node,ast.Import):names.extend(x.name.split('.')[0] for x in node.names)
            elif isinstance(node,ast.ImportFrom):assert node.level==0;names.append(node.module.split('.')[0])
            elif isinstance(node,ast.Call) and isinstance(node.func,ast.Name):assert node.func.id not in {'eval','exec','compile','__import__','open'}
        assert set(names)<=allowed|({x.removesuffix('.py') for x in p if x!='native_data.py'} if n=='native_data.py' else set())
        imports[n]=dict(imports=sorted(set(names)),top_level=[type(n).__name__ for n in a.body])
    wrapper=ast.parse((root/'native_data.py').read_bytes());pins=next(ast.literal_eval(n.value) for n in wrapper.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='PINS')
    assert pins=={n:v['sha256'] for n,v in p.items() if n!='native_data.py'}
    return lane,imports
def main():
    lane,imports=static();env={k:os.environ[k] for k in ('PATH','SYSTEMROOT','WINDIR','TMP','TEMP') if k in os.environ}
    r=subprocess.run([sys.executable,'-I','-B',str(HERE/'verify.py')],capture_output=True,cwd=HERE,timeout=180,env=env)
    assert r.returncode==0 and not r.stderr,r.stderr
    current=json.loads(r.stdout);prior=json.loads((HERE/'PRIOR_RECEIPT.json').read_bytes())
    if lane=='l08':
        assert current['case_count']==prior['case_count']==189
        assert current['counts']==prior['counts'] and current['cases']==prior['cases']
        lexical=next(x for x in current['cases'] if x['case']=='root-float-lexical-cap')
        assert lexical['native_exit']==0 and lexical['producer_exit']==2 and lexical['kind']=='lexical_difference'
        counts=current['counts'];total=189
    else:
        for k in ('cases','valid_paired','paired_refused','refusal_request_sha256','native_1mib_boundary'):assert current[k]==prior[k],k
        assert current['valid_paired']==106 and current['paired_refused']==15
        lexical=None;counts=dict(valid_paired=106,paired_refused=15,native_above_cap_refusal=1);total=122
    assert static()==(lane,imports)
    return dict(schema='pocket.lattice.native-v8-continuity.v1',claim=8250422123,lane=lane,main='db0b6da960390bb640a1d09b0a73bb60f70e61ae',wrapper_blob='cce25a34dc29b97a8abab03416de867aa5f4c27e',source_closure=39,prior_receipt_sha256=sha((HERE/'PRIOR_RECEIPT.json').read_bytes()),current_harness_receipt=current,static_import_review=imports,case_count=total,counts=counts,recorded_case_equality=True,lexical_discrepancy=lexical,unique_method_credit=0,scope='synthetic fixed native CLI continuity only; no MCP, host, provider, live or deployment')
if __name__=='__main__':print(json.dumps(main(),sort_keys=True,indent=2))
