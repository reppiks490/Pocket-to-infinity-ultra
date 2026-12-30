"""Exact known outputs and fail-closed controls for typed table transforms."""
import hashlib,json,pathlib,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_transforms'
CLI=[sys.executable,'-I','-B',str(HERE/'native_transform.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
manifest=json.loads((HERE/'manifest.json').read_text())
names={x['name'] for x in manifest}
def verify(unified=False):
    with tempfile.TemporaryDirectory(prefix='transform-qa-') as tmp:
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
                assert rpc('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'transform-fixtures','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
                listed=rpc('tools/list',{})['result']['tools']
            else:listed=json.loads(subprocess.check_output(CLI+['list'],text=True,cwd=tmp))
            assert [x for x in listed if x['name'] in names]==manifest
            T={'headers':['id','group','value','denom'],'rows':[[1,'A',4,2],[2,'B',9,3],[3,'A',None,2],[4,'A',6,0],[5,'B',3,1],[6,'A',4,2]]}
            F='table.filter_conditions';S='table.sort_stable';D='table.derive_numeric';R='table.group_running_sum';W='table.group_rolling_summary';Q='table.key_quality'
            def f(conditions,combine='all',table=T):return {'table':table,'conditions':conditions,'combine':combine}
            def test(field,op,value):return {'field':field,'op':op,'value':value}
            assert take(F,f([test('group','eq','A'),test('value','ge',4)]))['source_indices']==[0,3,5]
            assert take(F,f([test('group','eq','B'),{'field':'value','op':'is_null'}],'any'))['source_indices']==[1,2,4]
            mixed={'headers':['v'],'rows':[[1],[True],['1'],[None],[0]]}
            assert take(F,f([test('v','in',[True,None])],table=mixed))['source_indices']==[1,3]
            assert take(F,f([test('v','eq',1)],table=mixed))['source_indices']==[0]
            assert take(F,f([test('v','lt',2)],table=mixed))['source_indices']==[0,4]
            def key(field,kind='number',direction='asc',nulls='last'):return {'field':field,'type':kind,'direction':direction,'nulls':nulls}
            assert take(S,{'table':T,'keys':[key('group','text'),key('value',direction='desc')]})['source_indices']==[3,0,5,2,1,4]
            assert take(S,{'table':T,'keys':[key('value',direction='desc',nulls='first')]})['source_indices']==[2,1,3,0,5,4]
            assert take(S,{'table':{'headers':['v'],'rows':[[None],[True],[False],[True]]},'keys':[key('v','bool')]})['source_indices']==[2,1,3,0]
            def derive(op='divide',zero='null',table=T):return {'table':table,'left':'value','right':'denom','op':op,'output':'derived','zero_division':zero}
            z=take(D,derive());assert [v[-1] for v in z['table']['rows']]==[2,3,None,None,3,2] and z['missing_inputs']==1 and z['zero_denominators']==1
            for op,expected in [('add',[6,12,None,6,4,6]),('subtract',[2,6,None,6,2,2]),('multiply',[8,27,None,0,3,8])]:
                assert [v[-1] for v in take(D,derive(op))['table']['rows']]==expected
            def group(missing='skip',table=T):return {'table':table,'group_by':['group'],'measure':'value','output':'total','missing':missing}
            assert [v[-1] for v in take(R,group())['table']['rows']]==[4,9,4,10,12,14]
            assert [v[-1] for v in take(R,group('propagate'))['table']['rows']]==[4,9,None,None,12,None]
            def roll(stat='sum',missing='skip',window=2,periods=1):return {**group(missing),'window':window,'min_periods':periods,'statistic':stat}
            assert [v[-1] for v in take(W,roll())['table']['rows']]==[4,9,4,6,12,10]
            assert [v[-1] for v in take(W,roll('mean'))['table']['rows']]==[4,9,4,6,6,5]
            assert [v[-1] for v in take(W,roll('min','propagate'))['table']['rows']]==[4,9,None,None,3,4]
            assert [v[-1] for v in take(W,roll('max',periods=2))['table']['rows']]==[None,None,None,None,9,6]
            u={'headers':['v','x'],'rows':[[1,0],[True,1],[1,None],[None,3],['1',None],[True,2]]}
            z=take(Q,{'table':u,'key_columns':['v'],'required_columns':['x']})
            assert z=={'rows':6,'distinct_complete_keys':3,'missing_key_indices':[3],'duplicate_groups':[{'key':[1],'indices':[0,2]},{'key':[True],'indices':[1,5]}],'missing_required':[{'index':2,'columns':['x']},{'index':4,'columns':['x']}],'missing_counts':{'x':2},'valid':False}
            assert take(Q,{'table':T,'key_columns':['id'],'required_columns':['id']})['valid']
            assert take(Q,{'table':{'headers':['v'],'rows':[]},'key_columns':['v'],'required_columns':[]})['valid']
            assert used==names
            for n in names:reject(n,{'extra':True})
            for n,a in [
                (F,f([])),(F,f([test('no','eq',0)])),(F,f([test('value','lt',True)])),(F,f([test('value','is_null',None)])),(F,f([test('value','in',[])])),(F,f([test('value','eq',0)],table={'headers':['value','value'],'rows':[]})),(F,f([test('value','eq',1)],table={'headers':['value'],'rows':[[1,2]]})),
                (S,{'table':mixed,'keys':[key('v')]}),(S,{'table':T,'keys':[key('value'),key('value')]}),(S,{'table':T,'keys':[key('value',nulls='random')]}),
                (D,derive(zero='refuse')),(D,derive('power')),(D,{**derive(),'output':'id'}),(D,derive('multiply',table={'headers':['value','denom'],'rows':[[1e12,1e12]]})),(D,derive(table={'headers':['value','denom'],'rows':[[True,2]]})),
                (R,{**group(),'group_by':['group','group']}),(R,{**group(),'missing':'maybe'}),(R,group(table={'headers':['group','value'],'rows':[['A',1e12],['A',1e12]]})),
                (W,roll(window=0)),(W,roll(periods=3)),(W,roll('median')),(W,roll(window=True)),
                (Q,{'table':T,'key_columns':[],'required_columns':[]}),(Q,{'table':T,'key_columns':['id'],'required_columns':['unknown']}),(Q,{'table':{'headers':['prototype'],'rows':[]},'key_columns':['prototype'],'required_columns':[]}),
                ('unknown',{})]:reject(n,a)
            if unified:assert rpc('ping',{})['result']=={}
        finally:
            if p:p.stdin.close();p.wait(timeout=20)
        return {'entrypoints':len(names),'positive_calls':good,'refusals':bad,'scope':'Bounded typed table transforms; exact known outputs and refusal checks'}
if __name__=='__main__':print(json.dumps(verify('--unified' in sys.argv),indent=2))
