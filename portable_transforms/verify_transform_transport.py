"""Combined typed experiment table to editable XLSX."""
import base64,hashlib,io,json,pathlib,subprocess,sys,tempfile
from openpyxl import load_workbook
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_transforms'
CLI=[sys.executable,'-I','-B',str(HERE/'native_transform.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
with tempfile.TemporaryDirectory(prefix='pocket-transform-report-') as tmp:
    bad=[b'{"value":"1","value":"2"}',b'{"value":"1","\\u0076alue":"2"}',b'{"value":"\xff"}',b'{"value":NaN}',b' '*400001,b'{"value":"1","__proto__":{}}']
    for a in bad:
        r=subprocess.run(CLI+['call','table.filter_conditions'],input=a,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=tmp,timeout=10)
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
            assert ask('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'transform-task-qa','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
            listed=ask('tools/list',{})['result']['tools'];full=[r for v in json.loads((ROOT/'portable_unified/manifest.json').read_text()).values() for r in v];assert listed==full and len(listed)>=213
            raw=take('table.parse_delimited',{'text':'batch,group,qty,weight\nX1,A,4,8\nX2,B,2,6\nX3,A,3,9\nX4,B,0,2\nX5,A,2,4\nX6,B,1,NA','delimiter':',','types':['text','text','integer','number'],'null_tokens':['NA']})['table']
            quality=take('table.key_quality',{'table':raw,'key_columns':['batch'],'required_columns':['qty','weight']})
            assert quality['distinct_complete_keys']==6 and quality['missing_counts']=={'qty':0,'weight':1} and not quality['valid']
            subset=take('table.filter_conditions',{'table':raw,'conditions':[{'field':'qty','op':'gt','value':0},{'field':'weight','op':'not_null'}],'combine':'all'})
            assert subset['source_indices']==[0,1,2,4]
            order=take('table.sort_stable',{'table':subset['table'],'keys':[{'field':'group','type':'text','direction':'asc','nulls':'last'},{'field':'qty','type':'number','direction':'desc','nulls':'last'}]})
            assert order['source_indices']==[0,2,3,1]
            derived=take('table.derive_numeric',{'table':order['table'],'left':'weight','right':'qty','op':'divide','output':'unit_weight','zero_division':'refuse'})['table']
            running=take('table.group_running_sum',{'table':derived,'group_by':['group'],'measure':'weight','output':'running_weight','missing':'skip'})['table']
            rolling=take('table.group_rolling_summary',{'table':running,'group_by':['group'],'measure':'unit_weight','output':'rolling_mean','missing':'skip','window':2,'min_periods':1,'statistic':'mean'})['table']
            rows=[rolling['headers']]+rolling['rows']
            assert rows==[['batch','group','qty','weight','unit_weight','running_weight','rolling_mean'],['X1','A',4,8,2,8,2],['X3','A',3,9,3,17,2.5],['X5','A',2,4,2,21,2.5],['X2','B',2,6,3,6,3]]
            qa=[['Total rows','Missing weights','Duplicate keys'],[6,1,0]]
            book=take('pocket_native_workbook',{'sheets':[{'name':'Batches','rows':rows},{'name':'Quality','rows':qa}]})
            blob=base64.b64decode(book['data_base64'],validate=True);assert len(blob)==book['bytes'] and hashlib.sha256(blob).hexdigest()==book['sha256']
            w=load_workbook(io.BytesIO(blob));assert w.sheetnames==['Batches','Quality'];assert [list(r) for r in w['Batches'].values]==rows and [list(r) for r in w['Quality'].values]==qa;w.close()
            r=ask('tools/call',{'name':'table.sort_stable','arguments':{'table':raw,'keys':[{'field':'group','type':'number','direction':'asc','nulls':'last'}]}});assert 'error' in r;refused+=1
            p.stdin.write('{"jsonrpc":"2.0","id":999,"method":"tools/call","params":{"name":"table.filter_conditions","arguments":{"table":{},"table":{}}}}\n');p.stdin.flush();assert json.loads(p.stdout.readline())['error']['code']==-32700;refused+=1
            assert ask('ping',{})['result']=={}
            print(json.dumps({'distinct_routes':len(used),'positive_calls':good,'direct_transport_refusals':len(bad),'unified_refusals':refused,'workbook_readbacks':1,'verified_rows':rows,'quality_rows':qa,'scope':'Synthetic batch data parsed, filtered, sorted, derived, grouped windows and exact key QA to editable workbook; no provider calls.'},indent=2))
        finally:p.stdin.close();p.wait(timeout=20)
