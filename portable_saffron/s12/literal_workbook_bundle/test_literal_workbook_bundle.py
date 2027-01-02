import io,json,zipfile,unittest,hashlib
from xml.etree import ElementTree as E
from literal_workbook_bundle import generate
NS={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def audit(d,b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        assert z.testzip() is None
        m=json.loads(z.read('MANIFEST.json'));got=[];cells=0
        assert m['source_sha256']==hashlib.sha256(json.dumps(d,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode()).hexdigest()
        assert set(z.namelist())=={'MANIFEST.json'}|{p['file'] for p in m['parts']}
        for p in m['parts']:
            a=z.read(p['file']);assert hashlib.sha256(a).hexdigest()==p['sha256'] and len(a)==p['bytes']
            assert p['start']==len(got) and 0<p['data_rows']<=127 and p['literal_units']<=250000
            with zipfile.ZipFile(io.BytesIO(a)) as w:
                assert w.testzip() is None
                for i in (1,2):
                    root=E.fromstring(w.read(f'xl/worksheets/sheet{i}.xml'))
                    assert not root.findall('.//x:f',NS)
                    rows=[]
                    for row in root.findall('.//x:row',NS):
                        cc=row.findall('x:c',NS);assert len(cc)==m['columns'] and all(c.get('t')=='inlineStr' for c in cc)
                        rows.append([c.findtext('x:is/x:t',default='',namespaces=NS) for c in cc])
                    assert len(rows)==p['data_rows']+1
                    if i==1:
                        assert rows[0]==d['header'];got+=rows[1:];cells+=len(rows)*m['columns']
                        assert sum(len(v.encode('utf-16-le'))//2 for row in rows for v in row)==p['literal_units']
                    else:assert all(x=='text' for row in rows for x in row)
            assert p['end_exclusive']==len(got)
        assert got==d['rows']
        assert m['total_literal_units']==sum(p['literal_units'] for p in m['parts'])
        return dict(parts=[p['data_rows'] for p in m['parts']],units=[p['literal_units'] for p in m['parts']],data_rows=len(got),columns=m['columns'],value_positions_including_repeated_headers=cells,sha256=hashlib.sha256(b).hexdigest(),bytes=len(b))
class Tests(unittest.TestCase):
 def test_literal_unicode(self):
    d={'header':['A','B'],'rows':[['e\u0301','🙂'],['é','\r\n'],['','漢'],['=literal','1.00']]}
    b=generate(d);self.assertEqual(b,generate(d));self.assertEqual(audit(d,b)['parts'],[4])
 def test_maximum_rows(self):
    d={'header':['h'],'rows':[['a'*1900] for _ in range(512)]};a=audit(d,generate(d));self.assertEqual(a['parts'],[127,127,127,127,4])
 def test_exact_boundary(self):
    # 1 header unit; 61*4096 + 143 =249999 data units.
    d={'header':['h'],'rows':[['a'*4096] for _ in range(61)]+[['a'*143],['a']]}
    a=audit(d,generate(d));self.assertEqual(a['parts'],[62,1]);self.assertEqual(a['units'][0],250000)
 def test_single_row_infeasible(self):
    d={'header':['h'*4096]*32,'rows':[['a'*4096]*32]}
    with self.assertRaises(ValueError):generate(d)
 def test_invalid_text(self):
    for v in ('\x00','\ud800','_x0041_','🙂'*2049,False):
        with self.assertRaises(ValueError):generate({'header':['h'],'rows':[[v]]})
if __name__=='__main__':unittest.main()
