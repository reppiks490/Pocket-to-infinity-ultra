"""Independent exact committed-example extraction and negative checks."""
import base64,hashlib,json,pathlib,shutil,subprocess,sys,tempfile
HERE=pathlib.Path(__file__).resolve().parent
FILES=('materialize_examples.py','EXAMPLE_RECEIPT.json','EXAMPLE_ARTIFACTS.json')
def execute(folder,cwd):
    return subprocess.run([sys.executable,'-I','-B',str(folder/'materialize_examples.py')],cwd=cwd,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=20)
with tempfile.TemporaryDirectory(prefix='pocket-example-qa-') as temp:
    root=pathlib.Path(temp);source=root/'source';work=root/'work';source.mkdir();work.mkdir()
    for n in FILES:shutil.copyfile(HERE/n,source/n)
    expected=json.loads((source/'EXAMPLE_RECEIPT.json').read_text())['artifacts']
    encoded=json.loads((source/'EXAMPLE_ARTIFACTS.json').read_text())
    assert execute(source,work).returncode==0
    out=work/'pocket-committed-examples'
    assert {p.name for p in out.iterdir()}==set(expected)
    for n,v in expected.items():
        data=(out/n).read_bytes()
        assert data==base64.b64decode(encoded[n],validate=True)
        assert len(data)==v['bytes'] and hashlib.sha256(data).hexdigest()==v['sha256']
    assert execute(source,work).returncode!=0
    assert all((out/n).read_bytes()==base64.b64decode(encoded[n]) for n in expected)
    shutil.rmtree(out)
    changed=dict(encoded)
    name='inventory.csv';b=base64.b64decode(changed[name]);changed[name]=base64.b64encode(b+b'\n').decode()
    (source/'EXAMPLE_ARTIFACTS.json').write_text(json.dumps(changed))
    assert execute(source,work).returncode!=0 and not out.exists()
    changed=dict(encoded);changed['../unexpected.txt']='QQ=='
    (source/'EXAMPLE_ARTIFACTS.json').write_text(json.dumps(changed))
    assert execute(source,work).returncode!=0 and not out.exists() and not (work/'unexpected.txt').exists()
    print(json.dumps({'materialized_artifacts':len(expected),'refusals':3,'scope':'Exact committed synthetic examples only; no tool runtime'},indent=2))
