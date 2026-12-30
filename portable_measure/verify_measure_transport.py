"""Combined ordinary craft measurement report from exact units to editable XLSX."""
import base64,hashlib,io,json,pathlib,subprocess,sys,tempfile
from openpyxl import load_workbook
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_measure'
CLI=[sys.executable,'-I','-B',str(HERE/'native_measure.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
with tempfile.TemporaryDirectory(prefix='pocket-measure-report-') as tmp:
    bad=[b'{"value":"1","value":"2"}',b'{"value":"1","\\u0076alue":"2"}',b'{"value":"\xff"}',b'{"value":NaN}',b' '*400001,b'{"value":"1","__proto__":{}}']
    for a in bad:
        r=subprocess.run(CLI+['call','measure.significant_round'],input=a,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=tmp,timeout=10)
        assert r.returncode!=0 and not r.stdout
    with subprocess.Popen(GATE+['mcp'],cwd=tmp,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
        seq=good=refused=0;used=set()
        def ask(method,params):
            global seq
            seq+=1;p.stdin.write(json.dumps({'jsonrpc':'2.0','id':seq,'method':method,'params':params})+'\n');p.stdin.flush()
            r=json.loads(p.stdout.readline());assert r['id']==seq;return r
        def take(n,a):
            global good
            r=ask('tools/call',{'name':n,'arguments':a});assert 'result' in r,(n,r)
            good+=1;used.add(n);return json.loads(r['result']['content'][0]['text'])
        try:
            assert ask('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'measure-task-qa','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
            listed=ask('tools/list',{})['result']['tools'];full=[r for v in json.loads((ROOT/'portable_unified/manifest.json').read_text()).values() for r in v];assert listed==full and len(listed)>=201
            x=take('measure.convert',{'value':'2','from_unit':'in','to_unit':'mm','places':2})
            assert x['converted']=={'numerator':'254','denominator':'5','display':'50.80'}
            summary=take('measure.summarize',{'items':[{'value':'10','unit':'cm'},{'value':'50','unit':'mm'},{'value':None,'unit':'in'},{'value':x['converted']['display'],'unit':'mm'}],'to_unit':'mm','places':2})
            assert summary['count']==3 and summary['missing']==1 and summary['sum']=={'numerator':'1004','denominator':'5','display':'200.80'} and summary['mean']['display']=='66.93'
            u=take('measure.independent_sum',{'items':[{'value':'10','standard_uncertainty':'0.3','unit':'cm'},{'value':'50','standard_uncertainty':'4','unit':'mm'}],'to_unit':'mm','places':2})
            assert u['sum']['display']=='150.00' and u['standard_uncertainty_display']=='5.00'
            t=take('measure.tolerance_check',{'items':[{'value':'10','half_width':'0.1','unit':'cm'},{'value':'100','half_width':'3','unit':'mm'},{'value':'9','half_width':'0.2','unit':'cm'}],'to_unit':'mm','lower':'98','upper':'102','places':2})
            assert [i['status'] for i in t['items']]==['within','overlaps_boundary','outside']
            drawing=take('measure.scale_drawing',{'actual_length':u['sum']['display'],'actual_unit':'mm','drawing_unit':'mm','drawing_parts':1,'actual_parts':5,'places':2})
            assert drawing['drawing_length']['display']=='30.00'
            rounded=take('measure.significant_round',{'value':u['sum']['display'],'digits':3});assert rounded['scientific_display']=='1.50E+2'
            rows=[['Metric','Value','Unit'],['Converted length',50.8,'mm'],['Observed total',200.8,'mm'],['Missing',1,'record'],['Pair total',150,'mm'],['Pair standard uncertainty',5,'mm'],['Drawing length',30,'mm'],['Three significant digits',rounded['scientific_display'],'mm']]
            quality=[['Nominal','Lower','Upper','Status']]+[[i['nominal']['display'],i['interval_lower']['display'],i['interval_upper']['display'],i['status']] for i in t['items']]
            assert quality==[['Nominal','Lower','Upper','Status'],['100.00','99.00','101.00','within'],['100.00','97.00','103.00','overlaps_boundary'],['90.00','88.00','92.00','outside']]
            # Numeric cells reflect the verified exact rational outputs; no formulas.
            book=take('pocket_native_workbook',{'sheets':[{'name':'Summary','rows':rows},{'name':'Interval review','rows':quality}]})
            blob=base64.b64decode(book['data_base64'],validate=True);assert len(blob)==book['bytes'] and hashlib.sha256(blob).hexdigest()==book['sha256']
            w=load_workbook(io.BytesIO(blob));assert w.sheetnames==['Summary','Interval review'];assert [list(r) for r in w['Summary'].values]==rows and [list(r) for r in w['Interval review'].values]==quality;w.close()
            chart=take('pocket_native_workbook_chart',{'title':'Synthetic paper-strip count','categories':['First strip','Second strip','Third strip'],'series':[{'name':'Length mm','values':[100,50,50.8]}]})
            chartbytes=base64.b64decode(chart['data_base64'],validate=True);assert hashlib.sha256(chartbytes).hexdigest()==chart['sha256']
            w=load_workbook(io.BytesIO(chartbytes));assert len(w.active._charts)==1 and [w.active.cell(i,2).value for i in range(2,5)]==[100,50,50.8];w.close()
            r=ask('tools/call',{'name':'measure.convert','arguments':{'value':'1','from_unit':'C','to_unit':'delta_C','places':2}});assert 'error' in r;refused+=1
            p.stdin.write('{"jsonrpc":"2.0","id":999,"method":"tools/call","params":{"name":"measure.significant_round","arguments":{"value":"1","value":"2","digits":2}}}\n');p.stdin.flush();assert json.loads(p.stdout.readline())['error']['code']==-32700;refused+=1
            assert ask('ping',{})['result']=={}
            print(json.dumps({'distinct_routes':len(used),'positive_calls':good,'direct_transport_refusals':len(bad),'unified_refusals':refused,'workbook_readbacks':2,'verified_rows':rows,'interval_rows':quality,'scope':'Synthetic ordinary paper-strip measurements, exact units/uncertainty/tolerance and scale to actual editable workbook and native chart; no compliance claim.'},indent=2))
        finally:p.stdin.close();p.wait(timeout=20)
