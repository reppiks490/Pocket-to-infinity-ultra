"""Fixed exact Python L14-B split/assemble test-only parity projection."""
import json,sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[3]))
from portable_lattice.l14.chunks.chunk_transport import split,assemble
from portable_lattice.l14 import inert_table as l14
def tag(v):
    t=type(v)
    if v is None:return dict(type='null',value=None)
    if t is bool:return dict(type='boolean',value=v)
    if t is int:return dict(type='integer',value=str(v))
    if t is float:return dict(type='real',value=l14._canonical(v).decode('ascii'))
    if t is str:return dict(type='string',value=v)
    raise ValueError('bad cell')
def project(bundle):
    result=assemble(bundle);table=result['table']
    return dict(headers=table['headers'],rows=[[tag(v) for v in row] for row in table['rows']],
                table_sha256=result['table_sha256'],header_sha256=result['header_sha256'],manifest_verified=True)
if __name__=='__main__':
    raw=sys.stdin.buffer.read(8*1024*1024+1)
    if len(raw)>8*1024*1024:raise ValueError('test input limit')
    cases=json.loads(raw)
    if type(cases) is not list or len(cases)>500:raise ValueError('test case limit')
    out=[]
    for q in cases:
        spec=l14._parse(q.encode('utf-8'))
        bundle=split(spec['table'],spec['max_chunk_rows'])
        out.append(dict(bundle=bundle,expected=project(bundle)))
    print(json.dumps(out,ensure_ascii=True,separators=(',',':')))
