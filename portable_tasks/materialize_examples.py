"""Materialize exact committed synthetic artifacts without executing tools."""
import base64,hashlib,json,pathlib
HERE=pathlib.Path(__file__).resolve().parent
NAMES=frozenset(('inventory-input.jsonl','inventory.xlsx','inventory.csv','inventory-report.pdf',
 'research-forest.svg','research-report.docx','research-report.odt',
 'mountain.svg','mountain.png','mountain-alt.svg','mountain-alt.png'))
def materialize():
    manifest=json.loads((HERE/'EXAMPLE_RECEIPT.json').read_text(encoding='utf8'))['artifacts']
    encoded=json.loads((HERE/'EXAMPLE_ARTIFACTS.json').read_text(encoding='utf8'))
    if set(manifest)!=NAMES or set(encoded)!=NAMES:raise ValueError('Unexpected example inventory')
    checked={}
    for name in sorted(NAMES):
        s=encoded[name]
        if type(s) is not str or len(s)>100000:raise ValueError('Example bounds')
        data=base64.b64decode(s,validate=True)
        if len(data)!=manifest[name]['bytes'] or hashlib.sha256(data).hexdigest()!=manifest[name]['sha256']:
            raise ValueError('Example digest mismatch')
        checked[name]=data
    out=pathlib.Path.cwd()/'pocket-committed-examples';out.mkdir()
    for name,data in checked.items():
        with (out/name).open('xb') as f:f.write(data)
    print(f'Verified {len(checked)} synthetic example artifacts; saved in {out.name}/')
if __name__=='__main__':materialize()
