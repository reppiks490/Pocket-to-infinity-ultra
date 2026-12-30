"""Actual native transport controls and cross-tool stock-report task."""
import base64,hashlib,io,json,pathlib,subprocess,sys,tempfile
from openpyxl import load_workbook
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_tables'
CLI=['node','--disable-proto=throw','--max-old-space-size=256',str(HERE/'native_table.mjs')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
with tempfile.TemporaryDirectory(prefix='pocket-table-task-') as tmp:
    bad=[
        b'{"table":{"headers":["a"],"rows":[]},"table":{"headers":["b"],"rows":[]}}',
        b'{"table":{"headers":["a"],"rows":[],"\\u0072ows":[]}}',
        b'{"table":{"headers":["a"],"rows":[["\xff"]]}}',
        b'{"table":{"headers":["a"],"rows":'+b'['*40+b'0'+b']'*40+b'}}',
        b' '*400001,
        b'{"table":{"headers":["a"],"rows":[[1e999]]}}',
    ]
    for arg in bad:
        r=subprocess.run(CLI+['call','table.profile'],input=arg,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=tmp,timeout=10)
        assert r.returncode!=0 and not r.stdout
    with subprocess.Popen(GATE+['mcp'],cwd=tmp,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
        seq=0;good=0;refuse=0
        def ask(method,params):
            global seq
            seq+=1;p.stdin.write(json.dumps({'jsonrpc':'2.0','id':seq,'method':method,'params':params})+'\n');p.stdin.flush()
            r=json.loads(p.stdout.readline());assert r['id']==seq;return r
        def take(name,args):
            global good
            r=ask('tools/call',{'name':name,'arguments':args});assert 'result' in r,(name,r)
            good+=1;return json.loads(r['result']['content'][0]['text'])
        def reject(name,args):
            global refuse
            assert 'error' in ask('tools/call',{'name':name,'arguments':args})
            refuse+=1
        try:
            assert ask('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'table-task-qa','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
            listed=ask('tools/list',{})['result']['tools']
            expected=json.loads((HERE/'manifest_candidate.json').read_text());assert [x for x in listed if x['name'] in {item['name'] for item in expected}]==expected and len(listed)==sum(len(v) for v in json.loads((ROOT/'portable_unified/manifest.json').read_text()).values()) and len(listed)>=172
            parsed=take('table.parse_delimited',{'text':'sku,month,units\n001,Jan,2\n002,Jan,0\n001,Feb,NULL\n003,Feb,4\n','delimiter':',','types':['text','text','integer'],'null_tokens':['NULL']})
            assert parsed['table']['rows']==[['001','Jan',2],['002','Jan',0],['001','Feb',None],['003','Feb',4]]
            joined=take('table.join_exact',{'left':parsed['table'],'right':{'headers':['code','category'],'rows':[['001','A'],['002','B']]},'left_keys':['sku'],'right_keys':['code']})
            assert joined['matched']==3 and joined['unmatched']==1
            assert joined['table']['rows'][-1]==['003','Feb',4,None]
            summary=take('table.group_summary',{'table':joined['table'],'group_by':['right_category'],'measure':'units'})
            assert [(g['key'][0],g['sum'],g['missing']) for g in summary['groups']]==[('A',2,1),('B',0,0),(None,4,0)]
            pivot=take('table.pivot_summary',{'table':joined['table'],'row_by':'right_category','column_by':'month','measure':'units'})
            assert pivot['columns']==['Jan','Feb']
            assert [(r['key'],r['values'],r['observed_rows']) for r in pivot['rows']]==[('A',[2,None],[1,1]),('B',[0,None],[1,0]),(None,[None,4],[0,1])]
            wide={'headers':['category',*pivot['columns']],'rows':[[r['key'],*r['values']] for r in pivot['rows']]}
            long=take('table.unpivot',{'table':wide,'retain':['category'],'measure_columns':pivot['columns']})
            assert long['table']['rows']==[['A','Jan',2],['A','Feb',None],['B','Jan',0],['B','Feb',None],[None,'Jan',None],[None,'Feb',4]]
            profile=take('table.profile',{'table':long['table']})
            assert profile['columns'][2]['numeric']=={'count':3,'missing':3,'sum':6,'mean':2,'min':0,'max':4}
            # Workbook receives the actual grouped values, not a canned duplicate.
            rows=[['Category','Units','Missing']]+[[g['key'][0],g['sum'],g['missing']] for g in summary['groups']]
            book=take('pocket_native_workbook',{'rows':rows})
            blob=base64.b64decode(book['data_base64'],validate=True)
            assert len(blob)==book['bytes'] and hashlib.sha256(blob).hexdigest()==book['sha256']
            w=load_workbook(io.BytesIO(blob));assert [list(r) for r in w.active.values]==rows;w.close()
            read=take('doc.xlsx_read',{'data':book['data_base64']})
            assert read['headers']==rows[0] and read['rows']==rows[1:] and read['formula_count']==0
            reject('table.join_exact',{'left':parsed['table'],'right':{'headers':['code','category'],'rows':[['001','A'],['001','B']]},'left_keys':['sku'],'right_keys':['code']})
            # MCP outer duplicate-key check, not merely table module validation.
            p.stdin.write('{"jsonrpc":"2.0","id":999,"method":"tools/call","params":{"name":"table.profile","arguments":{"table":{"headers":["x"],"rows":[]},"table":{"headers":["y"],"rows":[]}}}}\n');p.stdin.flush()
            assert json.loads(p.stdout.readline())['error']['code']==-32700;refuse+=1
            assert ask('ping',{})['result']=={}
            print(json.dumps({'distinct_routes':8,'positive_calls':good,'direct_transport_refusals':len(bad),'unified_refusals':refuse,'workbook_readbacks':2,'grouped_rows':read['rows'],'scope':'Synthetic exact-key inventory tables; bounded CSV to workbook via one local MCP.'},indent=2))
        finally:p.stdin.close();p.wait(timeout=20)
