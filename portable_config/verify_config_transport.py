"""Full static project review, in-memory edit, typed contract and actual editable report."""
import base64,hashlib,io,json,pathlib,subprocess,sys,tempfile
from docx import Document
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_config'
CLI=[sys.executable,'-I','-B',str(HERE/'native_config.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
with tempfile.TemporaryDirectory(prefix='pocket-config-review-') as tmp:
    bad=[b'{"data":1,"data":2}',b'{"data":1,"\\u0064ata":2}',b'{"data":"\xff"}',b'{"data":NaN}',b' '*400001,b'{"data":{"__proto__":{}}}']
    for data in bad:
        r=subprocess.run(CLI+['call','config.json_profile'],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=tmp,timeout=10)
        assert r.returncode!=0 and not r.stdout
    with subprocess.Popen(GATE+['mcp'],cwd=tmp,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
        seq=good=refused=0;used=set()
        def ask(method,params):
            global seq
            seq+=1;p.stdin.write(json.dumps({'jsonrpc':'2.0','id':seq,'method':method,'params':params})+'\n');p.stdin.flush()
            r=json.loads(p.stdout.readline());assert r['id']==seq;return r
        def take(name,args):
            global good
            r=ask('tools/call',{'name':name,'arguments':args});assert 'result' in r,(name,r)
            good+=1;used.add(name);return json.loads(r['result']['content'][0]['text'])
        try:
            assert ask('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'config-task-qa','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
            listed=ask('tools/list',{})['result']['tools']
            full=[r for v in json.loads((ROOT/'portable_unified/manifest.json').read_text()).values() for r in v]
            assert listed==full and len(listed)>=184
            src='import math\nclass Garden:\n    def estimate(self, width, length):\n        return width * length\n'
            outline=take('code.python_outline',{'source':src})
            assert [x['name'] for x in outline['symbols']]==['Garden','Garden.estimate']
            config=take('config.toml_decode',{'text':'[project]\nname="garden"\nversion="1.0.0"\nplots=2\n'})
            data=config['data']
            profile=take('config.json_profile',{'data':data})
            assert profile['node_count']==5 and profile['type_counts']['integer']==1
            schema={'type':'object','properties':{'project':{'type':'object','properties':{'name':{'type':'string'},'version':{'type':'string'},'plots':{'type':'integer'}},'required':['name','version','plots'],'additionalProperties':False}},'required':['project'],'additionalProperties':False}
            original=take('config.schema_check',{'data':data,'schema':schema});assert original['valid'] and original['data_sha256']==profile['canonical_sha256']
            preview=take('config.patch_preview',{'data':data,'edits':[{'op':'replace','path':'/project/version','expected':'1.0.0','value':'1.1.0'},{'op':'replace','path':'/project/plots','expected':2,'value':3}]})
            assert preview['original_sha256']==original['data_sha256'] and data['project']['plots']==2
            revised=take('config.schema_check',{'data':preview['preview'],'schema':schema});assert revised['valid'] and revised['data_sha256']==preview['preview_sha256']
            rows=[['Class','Garden', 'Line 2'],['Method','Garden.estimate','Lines 3-4'],['Version',data['project']['version'],preview['preview']['project']['version']],['Plots',str(data['project']['plots']),str(preview['preview']['project']['plots'])],['Schema','Valid','Valid']]
            headers=['Item','Before','After']
            doc=take('pocket_native_docx_table',{'title':'Synthetic Garden configuration review','headers':headers,'rows':rows})
            blob=base64.b64decode(doc['data_base64'],validate=True);assert len(blob)==doc['bytes'] and hashlib.sha256(blob).hexdigest()==doc['sha256']
            d=Document(io.BytesIO(blob));assert [[c.text for c in row.cells] for row in d.tables[0].rows]==[headers,*rows]
            reject=ask('tools/call',{'name':'config.patch_preview','arguments':{'data':data,'edits':[{'op':'replace','path':'/project/plots','expected':9,'value':3}]}});assert 'error' in reject;refused+=1
            p.stdin.write('{"jsonrpc":"2.0","id":999,"method":"tools/call","params":{"name":"config.json_profile","arguments":{"data":1,"data":2}}}\n');p.stdin.flush();assert json.loads(p.stdout.readline())['error']['code']==-32700;refused+=1
            assert ask('ping',{})['result']=={}
            print(json.dumps({'distinct_routes':len(used),'positive_calls':good,'direct_transport_refusals':len(bad),'unified_refusals':refused,'docx_readbacks':1,'verified_rows':rows,'original_sha256':original['data_sha256'],'preview_sha256':revised['data_sha256'],'scope':'Supplied synthetic Python and TOML static review, typed contract, exact preview edit, independent editable Word report readback.'},indent=2))
        finally:p.stdin.close();p.wait(timeout=20)
