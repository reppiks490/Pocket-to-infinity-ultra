import sys,json,base64,hashlib,io,zipfile,decimal
from xml.etree import ElementTree as ET
from pathlib import Path
from astral_ods_web_ops import ods
cases=[];route='doc.ods_create';ns='urn:oasis:names:tc:opendocument:xmlns:'
T='{'+ns+'table:1.0}';O='{'+ns+'office:1.0}';X='{'+ns+'text:1.0}';M='{'+ns+'manifest:1.0}'
def norm(s):return s.replace('\r\n','\n').replace('\r','\n')
def cell_text(x):
    out=x.text or ''
    for c in x:
        if c.tag==X+'s':out+=' '*int(c.attrib[X+'c'])
        elif c.tag==X+'tab':out+='\t'
        elif c.tag==X+'line-break':out+='\n'
        else:raise AssertionError(c.tag)
        out+=c.tail or ''
    return out
def check(h,rows):
    args={'headers':h,'rows':rows};r=ods(args)
    raw=base64.b64decode(r['file']['base64'],validate=True);assert len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256']
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.namelist()==['mimetype','META-INF/manifest.xml','content.xml'] and z.testzip() is None
        assert z.read('mimetype')==b'application/vnd.oasis.opendocument.spreadsheet'
        assert all(i.compress_type==0 and not i.extra and i.date_time==(2000,1,1,0,0,0) for i in z.infolist())
        mf=ET.fromstring(z.read('META-INF/manifest.xml'))
        assert [x.attrib[M+'full-path'] for x in mf]==['/','content.xml']
        tree=ET.fromstring(z.read('content.xml'))
        assert not any(T+'formula' in v.attrib or any(k.endswith('}href') for k in v.attrib) for v in tree.iter())
        table=tree.find(O+'body').find(O+'spreadsheet').find(T+'table');assert table.attrib[T+'name']=='Data'
        assert table.find(T+'table-column').attrib[T+'number-columns-repeated']==str(len(h))
        ours=table.findall(T+'table-row');assert len(ours)==len(rows)+1
        numeric=0
        for xmlrow,original in zip(ours,[h]+rows):
            assert len(xmlrow)==len(h)
            for cell,v in zip(xmlrow,original):
                if v is None: assert not cell.attrib and not len(cell);continue
                typ=cell.attrib[O+'value-type'];literal=cell_text(cell.find(X+'p'))
                if type(v) is str: assert typ=='string' and literal==norm(v)
                elif type(v) is bool: assert typ=='boolean' and literal==cell.attrib[O+'boolean-value']==str(v).lower()
                else:
                    assert typ=='float' and decimal.Decimal(cell.attrib[O+'value'])==decimal.Decimal(str(v)) and literal==cell.attrib[O+'value'];numeric+=1
        assert r['numeric']==numeric and r['rows']==len(rows) and r['columns']==len(h)
    cases.append({'route':route,'arguments':args,'status':'EXECUTED','result':r})
samples=['Café & <notes> 🌱','研究資料','مرحبا بالعالم','A  B ','  leading','A\tB','A\nB','A\r\nB','A\rB','Quote " and apostrophe \'',' =literal','+literal','@literal','-literal','=SUM(A1:A2)','','<tag>','\u2028']
for i in range(400):
    s=samples[i%len(samples)]
    check(['Sample','Number','Flag','Empty'],[[s,(i-200)/1000,i%2==0,None],['Second',-i,False,'']])
check(['N'],[[0],[1e9],[-1e9],[0.000001],[-0.000001],[123.456789]])
check(['A','B','C','D'],[[i,None,True,'x'] for i in range(128)])
check([f'Column {i}' for i in range(24)],[[None]*24 for _ in range(41)])
check(['A'],[[' '],['x'*512],['  x  ']])
bad=[
 {'headers':[],'rows':[[1]]},
 {'headers':['A','A'],'rows':[[1,2]]},
 {'headers':['A\n'],'rows':[[1]]},
 {'headers':['A'*81],'rows':[[1]]},
 {'headers':['A'],'rows':[]},
 {'headers':['A'],'rows':[[1]]*129},
 {'headers':[f'C{i}' for i in range(25)],'rows':[[1]*25]},
 {'headers':[f'C{i}' for i in range(24)],'rows':[[1]*24]*42},
 {'headers':['A'],'rows':[[1,2]]},
 {'headers':['A'],'rows':[[{}]]},
 {'headers':['A'],'rows':[['a\0']]},
 {'headers':['A'],'rows':[['x'*513]]},
 {'headers':['A'],'rows':[['x'*512]]*16},
 {'headers':['A'],'rows':[[1e10]]},
 {'headers':['A'],'rows':[[0.0000001]]},
 {'headers':['A'],'rows':[[1.1234567]]},
 {'headers':['A'],'rows':[[1]],'extra':1},
 {'headers':['A'],'rows':[[['x']]]},
 {'headers':['A'],'rows':[['\uffff']]},
]
for a in bad:
    try:ods(a)
    except ValueError:pass
    else:raise AssertionError(('not refused',a))
    cases.append({'route':route,'arguments':a,'status':'REFUSED'})
Path(sys.argv[1] if len(sys.argv)>1 else '/tmp/ods-cases.json').write_text(json.dumps(cases,ensure_ascii=False))
print({'positive':len(cases)-len(bad),'refused':len(bad),'actual_zip_xml_typed_readback':True})
