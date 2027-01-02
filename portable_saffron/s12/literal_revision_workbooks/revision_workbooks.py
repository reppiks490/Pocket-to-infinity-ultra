"""Known generated before/after literal workbook bundle for exact stable IDs."""
import io,json,sys,zipfile,hashlib
from literal_revision import compare,sha,parse,MAX_JSON
from revision_roundtrip import roundtrip as revision_check
from literal_workbook_bundle import generate
from generated_roundtrip import roundtrip as workbook_check
ID='__row_id__'
def digest(b):return hashlib.sha256(b).hexdigest()
def generate_pair(d):
    r=compare(d);q=revision_check(d)
    if ID in r['header']:raise ValueError('reserved row identity header collision')
    files={};sides={}
    for name,table in (('before',d['before']),('after',d['after'])):
        if not table['rows']:
            sides[name]=dict(snapshot_sha256=sha(table),data_rows=0,archive_available=False,reason='empty snapshot; no fabricated row or workbook')
            continue
        grid=dict(header=[ID]+table['header'],rows=[[x['id']]+x['cells'] for x in table['rows']])
        check=workbook_check(grid);b=generate(grid)
        if digest(b)!=check['bundle_sha256'] or not check['exact_reconstruction']:raise ValueError('known bundle replay mismatch')
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            if z.testzip() is not None:raise ValueError('known bundle CRC')
            for n in z.namelist():files[name+'/'+n]=z.read(n)
        sides[name]=dict(snapshot_sha256=sha(table),data_rows=len(table['rows']),archive_available=True,grid_sha256=check['source_sha256'],original_bundle_sha256=check['bundle_sha256'],parts=check['parts'],value_positions=check['value_positions'],exact_generated_readback=True)
    manifest=dict(format='literal-revision-workbooks-v1',reserved_id_header=ID,revision=q,sides=sides,files=[dict(file=n,bytes=len(b),sha256=digest(b)) for n,b in sorted(files.items())],scope='Only own newly generated literal workbook output, exact ID and values; empty side manifest-only, no external archive reader, no formula evaluation or native Office.')
    files['REVISION.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w') as z:
        for n,b in sorted(files.items()):
            i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
    payload=out.getvalue()
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        if z.testzip() is not None or set(z.namelist())!=set(files) or any(z.read(n)!=b for n,b in files.items()):raise ValueError('pair readback')
    return payload
if __name__=='__main__':
    try:sys.stdout.buffer.write(generate_pair(parse(sys.stdin.read(MAX_JSON+1))))
    except (ValueError,TypeError,UnicodeError,RecursionError,zipfile.BadZipFile) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
