"""Mixed-denominator literal XLSX actual XML verification, no application launch."""
import json,hashlib,csv,io,zipfile
from xml.etree import ElementTree as E
from csv_envelope import fixtures
from dispersion_xlsx import generate as old_generate
from dispersion_xlsx_budgeted import generate,partition,literal_units
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def sha(x):return hashlib.sha256(x).hexdigest()
def check():
    results={}
    for name,d in fixtures().items():
        raw=json.dumps(d,sort_keys=True,separators=(',',':')).encode()
        try:old_generate(raw);prior='pass'
        except ValueError as e:prior=str(e)
        assert prior=='literal grid text budget'
        a=generate(raw);assert a==generate(raw)
        with zipfile.ZipFile(io.BytesIO(a)) as z:
            assert z.testzip() is None
            m=json.loads(z.read('MANIFEST.json'));s=z.read('dispersion.csv');assert sha(s)==m['csv_sha256']
            expected=list(csv.reader(io.StringIO(s.decode(),newline=''),strict=True))
            assert sum(x['data_rows'] for x in m['parts'])==146 and all(0<x['data_rows']<=127 and x['literal_utf16_units']<=250000 for x in m['parts']);got=[];max_cell=0
            for p in m['parts']:
                b=z.read(p['file']);assert sha(b)==p['sha256']
                with zipfile.ZipFile(io.BytesIO(b)) as w:
                    assert w.testzip() is None
                    for sh in ('sheet1','sheet2'):
                        root=E.fromstring(w.read(f'xl/worksheets/{sh}.xml'));assert not root.findall('.//x:f',NS)
                        rows=[]
                        for row in root.findall('.//x:row',NS):
                            cs=row.findall('x:c',NS);assert all(c.get('t')=='inlineStr' for c in cs)
                            rows.append([c.findtext('x:is/x:t',default='',namespaces=NS) for c in cs])
                        if sh=='sheet1':
                            assert rows[0]==expected[0];assert sum(literal_units(row) for row in rows)==p['literal_utf16_units'];assert p['start_data_row']==len(got)+1;got+=rows[1:];max_cell=max(max_cell,max(len(v.encode('utf-16-le'))//2 for row in rows for v in row))
                        else:assert all(v=='text' for row in rows for v in row)
            assert got==expected[1:] and len(got)==146
            results[name]=dict(prior_wrapper=prior,part_units=[p['literal_utf16_units'] for p in m['parts']],zip_bytes=len(a),zip_sha256=sha(a),csv_sha256=sha(s),json_bytes=len(z.read('dispersion.json')),data_rows=146,columns=22,parts=[p['data_rows'] for p in m['parts']],max_utf16=max_cell,positions=3212,formula_cells=0)
    # Exact boundary control: crafted literal row units, not arbitrary workbook input.
    h=['h'];rows=[['x'*4000]]*63
    groups=list(partition(h,rows));assert [len(x[1]) for x in groups]==[62,1] and all(x[2]<=250000 for x in groups)
    eq=list(partition(['h'],[['x'*249999],['x']]));assert [len(x[1]) for x in eq]==[1,1] and eq[0][2]==250000
    try:list(partition(['h'],[['x'*250000]]))
    except ValueError:pass
    else:raise AssertionError('oversize row accepted')
    return dict(results=results,boundary_controls=3,scope='Fixed mixed-denominator archive and XML literal cell readback on clean scratch; not actual Excel, native Pocket or browser qualification.')
if __name__=='__main__':print(json.dumps(check(),sort_keys=True,indent=2))
