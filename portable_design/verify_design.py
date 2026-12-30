"""Independent file readback for all seven fixed native operations."""
import base64,hashlib,io,json,pathlib,struct,subprocess,sys,tempfile,zipfile,xml.etree.ElementTree as ET
from docx import Document
from openpyxl import load_workbook
ROOT=pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory(prefix="pocket-design-qa-") as t:
    p=subprocess.Popen([sys.executable,'-I','-B',str(ROOT/'native_design.py'),'mcp'],cwd=t,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf8')
    seq=0;good=bad=0;readback=0
    def request(method,params):
        global seq
        seq+=1;p.stdin.write(json.dumps({'jsonrpc':'2.0','id':seq,'method':method,'params':params})+'\n');p.stdin.flush()
        r=json.loads(p.stdout.readline());assert r['id']==seq,r;return r
    def call(name,args):return request('tools/call',{'name':'pocket_native_'+name,'arguments':args})
    def take(name,args):
        global good
        r=call(name,args);assert 'result' in r,(name,r)
        good+=1;return json.loads(r['result']['content'][0]['text'])
    def reject(name,args):
        global bad
        assert 'error' in call(name,args),name;bad+=1
    def raw(d):
        b=base64.b64decode(d['data_base64'],validate=True)
        assert len(b)==d['bytes'] and hashlib.sha256(b).hexdigest()==d['sha256'];return b
    def verify_zip(b):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            assert z.testzip() is None
            for name in z.namelist():
                if name.endswith('.rels'):
                    e=ET.fromstring(z.read(name))
                    assert all(x.get('TargetMode')!='External' for x in e),name
            assert not any('vbaProject' in n or 'externalLink' in n for n in z.namelist())
    def svg(raw,w,h):
        root=ET.fromstring(raw)
        assert root.tag.endswith('svg') and (int(root.get('width')),int(root.get('height')))==(w,h)
        return root
    def png(raw,w,h):
        assert raw[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',raw[16:24])==(w,h)
    def verify_pdf(d,title):
        b=raw(d);assert b.startswith(b'%PDF-')
        q=pathlib.Path(t)/'report.pdf';q.write_bytes(b)
        result=subprocess.run(['pdftotext',str(q),'-'],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15).stdout.decode()
        assert title in result and 'Observed sample' in result
        if title=="Long report":assert result.count("\f")>=2
    title='Field report & notes'
    report={'title':title,'sections':[{'heading':'Summary','paragraphs':['Observed sample','Second paragraph']} ]}
    fixtures={
        'palette':{'title':'Colors & contrast','colors':['#000000','#FFFFFF','#176B87']},
        'schedule':{'days':10,'tasks':[{'label':'Read & review','start':1,'duration':3},{'label':'Finish','start':10,'duration':1}]},
        'docx':report,
        'pdf':report,
        'workbook':{'rows':[['Label','Value'],['=1+1',4],['hello',True],['empty',None]]},
        'workbook_chart':{'title':'Factory output','categories':['=1+1','South'],'series':[{'name':'Count','values':[7,3]}]},
        'docx_table':{'title':'Tools','headers':['Name','Count'],'rows':[['North','7'],['South','3']]}
    }
    try:
        request('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'qa','version':'1'}})
        assert request('tools/list',{})['result']['tools']==json.loads((ROOT/'manifest.json').read_text())
        for name,args in fixtures.items():
            d=take(name,args)
            if name=='palette':
                v=base64.b64decode(d['svg'],validate=True);q=base64.b64decode(d['png'],validate=True)
                assert hashlib.sha256(v).hexdigest()==d['svg_sha256'] and hashlib.sha256(q).hexdigest()==d['png_sha256']
                e=svg(v,720,280);png(q,720,280);assert any(el.text=='Colors & contrast' for el in e.iter())
                assert d['colors']==['#000000','#ffffff','#176b87']
            elif name=='schedule':
                v=d['svg'].encode();assert hashlib.sha256(v).hexdigest()==d['sha256'];e=svg(v,814,153)
                assert any(el.text=='Read & review' for el in e.iter())
                e2=take(name,dict(args,render_png=True));assert e2['svg']==d['svg'];q=base64.b64decode(e2['png_base64'],validate=True);png(q,e2['width'],e2['height']);assert hashlib.sha256(q).hexdigest()==e2['png_sha256'];readback+=1
            elif name=='docx':
                b=raw(d);verify_zip(b);q=Document(io.BytesIO(b));assert title in [x.text for x in q.paragraphs] and 'Observed sample' in [x.text for x in q.paragraphs]
            elif name=='pdf':verify_pdf(d,title)
            elif name=='workbook':
                b=raw(d);verify_zip(b);w=load_workbook(io.BytesIO(b));s=w.active;assert s['A2'].value=='=1+1' and s['A2'].data_type=='s' and s['B2'].value==4 and s['B3'].value is True and s['B4'].value is None;w.close()
                e=take(name,{'sheets':[{'name':'One','rows':[['x',1]]},{'name':'Two','rows':[['y',2]]}]});b=raw(e);verify_zip(b);w=load_workbook(io.BytesIO(b));assert w.sheetnames==['One','Two'] and w['Two']['B1'].value==2;w.close();readback+=1
            elif name=='workbook_chart':
                b=raw(d);verify_zip(b);w=load_workbook(io.BytesIO(b));s=w.active;assert s['A2'].data_type=='s' and s['A2'].value=='=1+1' and s['B2'].value==7 and len(s._charts)==1;w.close()
                with zipfile.ZipFile(io.BytesIO(b)) as z:assert 'xl/charts/chart1.xml' in z.namelist()
            elif name=='docx_table':
                b=raw(d);verify_zip(b);q=Document(io.BytesIO(b));assert [[c.text for c in r.cells] for r in q.tables[0].rows]==[['Name','Count'],['North','7'],['South','3']]
                with zipfile.ZipFile(io.BytesIO(b)) as z:assert b'w:tblHeader' in z.read('word/document.xml')
            readback+=1
            reject(name,{});reject(name,dict(args,extra=True));reject(name,[])
        # Additional independent boundary artifacts, not merely repeated examples.
        d=take('palette',{'title':'Two colors','colors':['#000000','#ffffff']});v=base64.b64decode(d['svg'],validate=True);e=svg(v,720,280)
        labels={el.text:el.get('fill') for el in e.iter() if el.text in ('#000000','#FFFFFF')};assert labels=={'#000000':'#ffffff','#FFFFFF':'#000000'};readback+=1
        d=take('schedule',{'days':1,'tasks':[{'label':'Same day','start':1,'duration':1}]});e=svg(d['svg'].encode(),800,123)
        assert any(el.tag.endswith('rect') and el.get('width')=='560.000' for el in e.iter());readback+=1
        d=take('docx',{'title':'Unicode résumé','sections':[{'heading':'Résumé','paragraphs':['Café and 東京']}]});b=raw(d);verify_zip(b);q=Document(io.BytesIO(b));assert any(x.text=='Café and 東京' for x in q.paragraphs);readback+=1
        d=take('pdf',{'title':'Long report','sections':[{'heading':'Page test','paragraphs':['Observed sample '+('Local analysis. '*85)]*6}]});verify_pdf(d,'Long report');readback+=1
        d=take('workbook_chart',{'title':'Mixed signed values','categories':['a','b'],'series':[{'name':'First','values':[-3,0]},{'name':'Second','values':[4,-5]}]});b=raw(d);verify_zip(b);w=load_workbook(io.BytesIO(b));assert w.active['B2'].value==-3 and w.active['C3'].value==-5 and len(w.active._charts[0].series)==2;w.close();readback+=1
        for n,a in [
            ('palette',{'title':'bad','colors':['transparent','#000000']}),
            ('schedule',{'days':2,'tasks':[{'label':'bad','start':2,'duration':2}]}),
            ('schedule',dict(fixtures['schedule'],render_png=1)),
            ('docx',{'title':'x','sections':[{'heading':'y','paragraphs':['x'*2001]}]}),
            ('pdf',{'title':'非ASCII','sections':report['sections']}),
            ('workbook',{'rows':[[1,2],[3]]}),
            ('workbook',{'sheets':[{'name':'One','rows':[[1]]},{'name':'one','rows':[[2]]}]}),
            ('workbook_chart',dict(fixtures['workbook_chart'],series=[{'name':'x','values':[1]}])),
            ('docx_table',dict(fixtures['docx_table'],headers=['Name','Name'])),
            ('unknown',{})
        ]:reject(n,a)
        assert request('ping',{})['result']=={}
        print(json.dumps({'entrypoints':len(fixtures),'actual_positive':good,'refusals':bad,'independent_artifact_readbacks':readback}))
    finally:p.stdin.close();p.wait(timeout=20);p.stdout.close();p.stderr.close()
