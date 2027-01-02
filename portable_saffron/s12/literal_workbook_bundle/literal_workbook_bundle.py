"""Export explicit literal text grid as ordered, bounded XLSX parts."""
import base64,hashlib,io,json,sys,zipfile
from literal_grid_units import measure,parse,MAX_JSON
from row_budget import plan
from literal_allocation_xlsx import build
def sha(b):return hashlib.sha256(b).hexdigest()
def generate(d):
    m=measure(d)
    p=plan(dict(header_units=m['header_units'],row_units=m['row_units'],row_limit=127,unit_limit=250000))
    files={};parts=[]
    for x in p['parts']:
        header=d['header'];rows=d['rows'][x['start']:x['end_exclusive']]
        r=build({'rows':[[{'type':'text','value':v} for v in row] for row in [header]+rows]})
        b=base64.b64decode(r['xlsx_base64'],validate=True)
        if sha(b)!=r['sha256'] or r['row_count']!=len(rows)+1 or r['column_count']!=m['columns']:raise ValueError('builder receipt mismatch')
        name=f"part-{x['part']:03d}.xlsx"
        files[name]=b;parts.append(dict(x,file=name,sha256=sha(b),bytes=len(b)))
    manifest=dict(format='literal-workbook-bundle-v1',source_sha256=m['source_sha256'],columns=m['columns'],data_rows=p['declared_rows'],source_units=m['total_source_units'],max_cell_units=m['max_cell_units'],row_limit=127,unit_limit=250000,repeated_header_units=p['repeated_header_units'],total_literal_units=p['total_literal_units'],parts=parts,scope='Static literal text only, ordered parts, repeated header, no formula execution or native Office claim.')
    files['MANIFEST.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(files.items()):
            i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
    payload=out.getvalue()
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        if z.testzip() is not None or set(z.namelist())!=set(files) or any(z.read(n)!=b for n,b in files.items()):raise ValueError('archive mismatch')
    return payload
if __name__=='__main__':
    try:sys.stdout.buffer.write(generate(parse(sys.stdin.read(MAX_JSON+1))))
    except (ValueError,TypeError,UnicodeError,RecursionError,zipfile.BadZipFile) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
