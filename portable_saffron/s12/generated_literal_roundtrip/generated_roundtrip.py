"""Generate a known literal bundle and independently roundtrip its static text."""
import hashlib,io,json,sys,zipfile
from xml.etree import ElementTree as E
from literal_grid_units import measure,parse,MAX_JSON
from literal_workbook_bundle import generate
from row_budget import plan
from literal_reassemble import reassemble
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def sha(b):return hashlib.sha256(b).hexdigest()
def column(n):
    s=''
    while n:n,r=divmod(n-1,26);s=chr(65+r)+s
    return s
def roundtrip(d):
    # Only read bytes immediately returned by this reviewed generator.
    m=measure(d);p=plan(dict(header_units=m['header_units'],row_units=m['row_units'],row_limit=127,unit_limit=250000))
    b=generate(d);parts=[];value_positions=0
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        manifest=json.loads(z.read('MANIFEST.json'))
        if z.testzip() is not None or len(z.namelist())!=p['part_count']+1 or set(z.namelist())!={'MANIFEST.json'}|{f'part-{i:03d}.xlsx' for i in range(1,p['part_count']+1)}:raise ValueError('known generated members')
        for k,v in dict(source_sha256=m['source_sha256'],data_rows=len(d['rows']),columns=m['columns'],total_literal_units=p['total_literal_units'],source_units=m['total_source_units'],max_cell_units=m['max_cell_units'],row_limit=127,unit_limit=250000,repeated_header_units=p['repeated_header_units'],format='literal-workbook-bundle-v1').items():
            if manifest.get(k)!=v:raise ValueError('manifest mismatch '+k)
        if len(manifest['parts'])!=p['part_count']:raise ValueError('manifest part count')
        for i,(x,y) in enumerate(zip(p['parts'],manifest['parts']),1):
            name=f'part-{i:03d}.xlsx';a=z.read(name)
            if y!=dict(x,file=name,sha256=sha(a),bytes=len(a)):raise ValueError('part receipt mismatch')
            with zipfile.ZipFile(io.BytesIO(a)) as w:
                if w.testzip() is not None or set(w.namelist())!={'[Content_Types].xml','_rels/.rels','xl/workbook.xml','xl/_rels/workbook.xml.rels','xl/worksheets/sheet1.xml','xl/worksheets/sheet2.xml'} or len(w.namelist())!=6:raise ValueError('known workbook members')
                matrices=[]
                for sn in (1,2):
                    root=E.fromstring(w.read(f'xl/worksheets/sheet{sn}.xml'))
                    rr=root.findall('x:sheetData/x:row',NS)
                    if root.findall('.//x:f',NS) or len(rr)!=x['data_rows']+1:raise ValueError('literal rows')
                    matrix=[]
                    for ri,r in enumerate(rr,1):
                        cs=r.findall('x:c',NS)
                        if r.get('r')!=str(ri) or len(cs)!=m['columns']:raise ValueError('literal row coordinates')
                        row=[]
                        for ci,c in enumerate(cs,1):
                            t=c.find('x:is/x:t',NS)
                            if c.get('r')!=column(ci)+str(ri) or c.get('t')!='inlineStr' or t is None:raise ValueError('literal cell')
                            row.append(t.text or '')
                        matrix.append(row)
                    matrices.append(matrix)
                if any(v!='text' for r in matrices[1] for v in r):raise ValueError('literal type grid')
            v=matrices[0];value_positions+=len(v)*m['columns']
            parts.append(dict(part=i,start=x['start'],end_exclusive=x['end_exclusive'],header=v[0],rows=v[1:]))
    restored=reassemble(dict(header=d['header'],data_rows=len(d['rows']),source_sha256=m['source_sha256'],parts=parts))
    if restored['grid']!=d:raise ValueError('source mismatch')
    return dict(source_sha256=m['source_sha256'],bundle_sha256=sha(b),bundle_bytes=len(b),data_rows=len(d['rows']),columns=m['columns'],parts=[x['data_rows'] for x in p['parts']],part_units=[x['literal_units'] for x in p['parts']],value_positions=value_positions,exact_reconstruction=True,formula_cells=0,scope='Only newly generated literal workbook bytes in memory, static XML readback; no external archive reader, Office or installed Pocket.')
if __name__=='__main__':
    try:print(json.dumps(roundtrip(parse(sys.stdin.read(MAX_JSON+1))),sort_keys=True,indent=2))
    except (ValueError,TypeError,UnicodeError,RecursionError,zipfile.BadZipFile,E.ParseError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
