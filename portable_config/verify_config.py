"""Exact known outputs and fail-closed controls for static config helpers."""
import hashlib,json,pathlib,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_config'
CLI=[sys.executable,'-I','-B',str(HERE/'native_config.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
manifest=json.loads((HERE/'manifest.json').read_text())
names={x['name'] for x in manifest}
def verify(unified=False):
    with tempfile.TemporaryDirectory(prefix='config-qa-') as tmp:
        p=None;seq=good=bad=0;used=set()
        if unified:p=subprocess.Popen(GATE+['mcp'],cwd=tmp,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        def rpc(method,params):
            nonlocal seq
            seq+=1;p.stdin.write(json.dumps({'jsonrpc':'2.0','id':seq,'method':method,'params':params})+'\n');p.stdin.flush()
            r=json.loads(p.stdout.readline());assert r['id']==seq;return r
        def call(n,a):
            if unified:
                r=rpc('tools/call',{'name':n,'arguments':a})
                return None if 'error' in r else json.loads(r['result']['content'][0]['text'])
            r=subprocess.run(CLI+['call',n],input=json.dumps(a),text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=10,cwd=tmp)
            return None if r.returncode else json.loads(r.stdout)
        def take(n,a):
            nonlocal good
            r=call(n,a);assert r is not None,(n,a);used.add(n);good+=1;return r
        def reject(n,a):
            nonlocal bad
            assert call(n,a) is None,(n,a);bad+=1
        try:
            if unified:
                assert rpc('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'config-fixtures','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
                listed=rpc('tools/list',{})['result']['tools']
            else:listed=json.loads(subprocess.check_output(CLI+['list'],text=True,cwd=tmp))
            assert [x for x in listed if x['name'] in names]==manifest
            src='import math as m\nfrom . import sample\nclass Plot:\n    async def draw(self, /, x, *args, k=1, **kw):\n        return x\n    class Inner:\n        pass\ndef label():\n    return "α"\nraise RuntimeError("must not execute")\n'
            r=take('code.python_outline',{'source':src})
            assert r['source_sha256']==hashlib.sha256(src.encode()).hexdigest()
            assert [(x['name'],x['kind'],x['line_start'],x['line_end']) for x in r['symbols']]==[('Plot','class',3,7),('Plot.draw','async_function',4,5),('Plot.Inner','class',6,7),('label','function',8,9)]
            assert r['symbols'][1]['parameters']==['self','x','k'] and r['symbols'][1]['vararg']=='args' and r['symbols'][1]['kwarg']=='kw'
            assert r['imports']==[{'scope':'','line':1,'module':None,'relative_level':0,'names':[{'name':'math','alias':'m'}]},{'scope':'','line':2,'module':None,'relative_level':1,'names':[{'name':'sample','alias':None}]}]
            r=take('code.python_outline',{'source':'# Empty\n'});assert not r['symbols'] and not r['imports']
            r=take('code.python_outline',{'source':'class C:\n    from .x import y\n    def f(self):\n        import hidden\n'});assert r['imports'][0]['scope']=='C' and len(r['imports'])==1
            t='[project]\nname="garden"\nversion="1.2.0"\nactive=true\ncreated=2026-01-02\nwhen=2026-01-02T03:04:05+02:00\nlocal=2026-01-02T03:04:05\ntime=03:04:05\nnums=[1, 1.5, 0]\n'
            r=take('config.toml_decode',{'text':t});v=r['data']['project']
            assert v=={'name':'garden','version':'1.2.0','active':True,'created':{'$toml_type':'local_date','iso':'2026-01-02'},'when':{'$toml_type':'offset_datetime','iso':'2026-01-02T03:04:05+02:00'},'local':{'$toml_type':'local_datetime','iso':'2026-01-02T03:04:05'},'time':{'$toml_type':'local_time','iso':'03:04:05'},'nums':[1,1.5,0]}
            assert r['source_sha256']==hashlib.sha256(t.encode()).hexdigest()
            assert take('config.toml_decode',{'text':''})['data']=={}
            assert take('config.toml_decode',{'text':'x=1_000.25\nzero=-0.0'})['data']=={'x':1000.25,'zero':-0.0}
            r=take('config.json_profile',{'data':{'a':[0,1.5,False,None],'b':'x','c':{}}})
            assert r['node_count']==8 and r['max_depth']==2 and r['type_counts']=={'array':1,'boolean':1,'integer':1,'null':1,'number':1,'object':2,'string':1}
            assert r['top_level_fields']==[{'key':'a','type':'array'},{'key':'b','type':'string'},{'key':'c','type':'object'}]
            assert r['canonical_sha256']==hashlib.sha256(b'{"a":[0,1.5,false,null],"b":"x","c":{}}').hexdigest()
            assert take('config.json_profile',{'data':None})['type_counts']['null']==1
            schema={'type':'object','properties':{'count':{'type':'integer'},'tags':{'type':'array','items':{'type':'string'}},'x/y':{'type':'number'}},'required':['count','tags'],'additionalProperties':False}
            assert take('config.schema_check',{'data':{'count':0,'tags':[],'x/y':1},'schema':schema})['valid']
            r=take('config.schema_check',{'data':{'count':False,'x/y':'x','x~y':0},'schema':schema});assert not r['valid']
            assert r['errors']==[{'path':'/tags','code':'MISSING'},{'path':'/count','code':'TYPE','expected':'integer','actual':'boolean'},{'path':'/x~1y','code':'TYPE','expected':'number','actual':'string'},{'path':'/x~0y','code':'EXTRA'}]
            r=take('config.schema_check',{'data':{'count':1,'tags':['x',None]},'schema':schema});assert r['errors']==[{'path':'/tags/1','code':'TYPE','expected':'string','actual':'null'}]
            d={'a/b':{'~x':0},'list':[False,2],'remove':None}
            e=[{'op':'test','path':'/list/0','expected':False},{'op':'replace','path':'/a~1b/~0x','expected':0,'value':3},{'op':'replace','path':'/list/1','expected':2,'value':1},{'op':'add','path':'/new','value':'yes'},{'op':'remove','path':'/remove','expected':None}]
            r=take('config.patch_preview',{'data':d,'edits':e});assert r['preview']=={'a/b':{'~x':3},'list':[False,1],'new':'yes'} and d['remove'] is None
            assert r['original_sha256']==hashlib.sha256(b'{"a/b":{"~x":0},"list":[false,2],"remove":null}').hexdigest()
            assert r['preview_sha256']==hashlib.sha256(b'{"a/b":{"~x":3},"list":[false,1],"new":"yes"}').hexdigest()
            r=take('config.patch_preview',{'data':{},'edits':[{'op':'add','path':'/','value':0}]});assert r['preview']=={'':0}
            assert used==names
            for n in names:reject(n,{'extra':True})
            for n,a in [
              ('code.python_outline',{'source':'def broken('}),('code.python_outline',{'source':'#x\n'*1501}),('code.python_outline',{'source':'x'*50001}),
              ('config.toml_decode',{'text':'x=1\nx=2'}),('config.toml_decode',{'text':'x=nan'}),('config.toml_decode',{'text':'x=1e-999'}),('config.toml_decode',{'text':'x=9007199254740992'}),('config.toml_decode',{'text':'"$toml_type"="fake"'}),
              ('config.json_profile',{'data':9007199254740992}),('config.json_profile',{'data':[0]*5001}),('config.json_profile',{'data':{'constructor':1}}),
              ('config.schema_check',{'data':{},'schema':{'type':'object','$ref':'other'}}),('config.schema_check',{'data':{},'schema':{'type':'object','required':['x']}}),('config.schema_check',{'data':[],'schema':{'type':'array'}}),('config.schema_check',{'data':1,'schema':{'type':'integer','items':{}}}),
              ('config.patch_preview',{'data':{'x':0},'edits':[{'op':'replace','path':'/x','expected':False,'value':1}]}),
              ('config.patch_preview',{'data':{'x':0},'edits':[{'op':'add','path':'/x','value':1}]}),
              ('config.patch_preview',{'data':{'x':0},'edits':[{'op':'replace','path':'/x','expected':0,'value':1},{'op':'test','path':'/x','expected':0}]}),
              ('config.patch_preview',{'data':[0],'edits':[{'op':'remove','path':'/0','expected':0}]}),
              ('config.patch_preview',{'data':[0],'edits':[{'op':'test','path':'/00','expected':0}]}),
              ('config.patch_preview',{'data':{},'edits':[{'op':'add','path':'/a~2','value':1}]}),
              ('config.patch_preview',{'data':{},'edits':[{'op':'add','path':'','value':1}]}),
              ('config.patch_preview',{'data':{},'edits':[{'op':'add','path':'/prototype','value':1}]}),
              ('unknown',{})]:reject(n,a)
            if unified:assert rpc('ping',{})['result']=={}
        finally:
            if p:p.stdin.close();p.wait(timeout=20)
        return {'entrypoints':len(names),'positive_calls':good,'refusals':bad,'scope':'Static AST outlines, typed TOML JSON, bounded data profile, structural schema, exact edit previews; no source execution or file writes'}
if __name__=='__main__':print(json.dumps(verify('--unified' in sys.argv),indent=2))
