"""Combined abstract component diagram to editable XLSX."""
import base64,hashlib,io,json,pathlib,subprocess,sys,tempfile
from openpyxl import load_workbook
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_diagram'
CLI=[sys.executable,'-I','-B',str(HERE/'native_diagram.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
with tempfile.TemporaryDirectory(prefix='pocket-diagram-report-') as tmp:
    bad=[b'{"value":"1","value":"2"}',b'{"value":"1","\\u0076alue":"2"}',b'{"value":"\xff"}',b'{"value":NaN}',b' '*400001,b'{"value":"1","__proto__":{}}']
    for a in bad:
        r=subprocess.run(CLI+['call','diagram.degree_summary'],input=a,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=tmp,timeout=10)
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
            assert ask('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'diagram-task-qa','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
            listed=ask('tools/list',{})['result']['tools'];full=[r for v in json.loads((ROOT/'portable_unified/manifest.json').read_text()).values() for r in v];assert listed==full and len(listed)>=219
            parsed=take('table.parse_delimited',{'text':'part_a,part_b\nShelf,Bracket\nBracket,Bolt\nShelf,Bolt\nPanel,Trim','delimiter':',','types':['text','text'],'null_tokens':[]})['table']
            diagram={'nodes':['Shelf','Bracket','Bolt','Panel','Trim','Spare'],'edges':parsed['rows']}
            degree=take('diagram.degree_summary',{'diagram':diagram});assert degree['degree_sum']==8 and degree['isolates']==['Spare']
            comps=take('diagram.components',{'diagram':diagram});assert comps['component_count']==3
            forest=take('diagram.forest_summary',{'diagram':diagram});assert forest['cycle_rank']==1
            matrix=take('diagram.adjacency_matrix',{'diagram':diagram})
            restored=take('diagram.from_adjacency',{'nodes':matrix['nodes'],'matrix':matrix['matrix']})['diagram']
            comparison=take('diagram.compare_structure',{'before':diagram,'after':restored});assert comparison['unchanged']
            rows=[['Part','Degree']]+[[r['node'],r['degree']] for r in degree['degrees']]
            matrix_rows=[['Part']+matrix['nodes']]+[[n]+r for n,r in zip(matrix['nodes'],matrix['matrix'])]
            summary=[['Component','Parts','Edges','Cycle rank']]+[[i+1,len(r['nodes']),r['edges'],r['cycle_rank']] for i,r in enumerate(forest['components'])]
            assert rows==[['Part','Degree'],['Shelf',2],['Bracket',2],['Bolt',2],['Panel',1],['Trim',1],['Spare',0]]
            assert summary==[['Component','Parts','Edges','Cycle rank'],[1,3,3,1],[2,2,1,0],[3,1,0,0]]
            book=take('pocket_native_workbook',{'sheets':[{'name':'Degrees','rows':rows},{'name':'Adjacency','rows':matrix_rows},{'name':'Components','rows':summary}]})
            blob=base64.b64decode(book['data_base64'],validate=True);assert len(blob)==book['bytes'] and hashlib.sha256(blob).hexdigest()==book['sha256']
            w=load_workbook(io.BytesIO(blob));assert w.sheetnames==['Degrees','Adjacency','Components'];assert [list(r) for r in w['Degrees'].values]==rows and [list(r) for r in w['Adjacency'].values]==matrix_rows and [list(r) for r in w['Components'].values]==summary;w.close()
            r=ask('tools/call',{'name':'diagram.from_adjacency','arguments':{'nodes':['A'],'matrix':[[1]]}});assert 'error' in r;refused+=1
            p.stdin.write('{"jsonrpc":"2.0","id":999,"method":"tools/call","params":{"name":"diagram.degree_summary","arguments":{"diagram":{},"diagram":{}}}}\n');p.stdin.flush();assert json.loads(p.stdout.readline())['error']['code']==-32700;refused+=1
            assert ask('ping',{})['result']=={}
            print(json.dumps({'distinct_routes':len(used),'positive_calls':good,'direct_transport_refusals':len(bad),'unified_refusals':refused,'workbook_readbacks':1,'degree_rows':rows,'component_rows':summary,'matrix_rows':matrix_rows,'scope':'Synthetic abstract component diagram to editable workbook, exact adjacency and structure comparison; no external exploration or provider calls.'},indent=2))
        finally:p.stdin.close();p.wait(timeout=20)
