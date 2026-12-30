"""Independent small numerical examples for the 23 existing bounded operations and table methods."""
import base64,hashlib,json,math,pathlib,subprocess,sys,tempfile,xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parents[1];HERE=ROOT/'portable_operations'
CMD=['node','--disable-proto=throw','--max-old-space-size=256',str(HERE/'native_operations.mjs')]


travel=[[0,2,3],[2,0,1],[3,1,0]]
fixtures={
 'logistics.transship':({'balance':[3,-3],'arcs':[{'from':0,'to':1,'lower':1,'capacity':3,'cost':2}]},{'shipped':[3],'net':[3,-3],'cost':6}),
 'logistics.perishables':({'demand':[2,2],'holding':1,'lots':[{'units':2,'price':3,'available':0,'expires':0},{'units':2,'price':4,'available':1,'expires':1}]},{'allocation':[[2,0],[0,2]],'buy':[2,2],'cost':14}),
 'logistics.roster':({'rest':1,'shifts':[{'start':0,'end':2},{'start':3,'end':5}],'workers':[{'limit':2,'costs':[1,2]},{'limit':2,'costs':[4,5]}]},{'assigned':[0,0],'counts':[2,0],'cost':3}),
 'logistics.duties':({'trips':[{'from':0,'to':1,'start':0,'end':2},{'from':1,'to':0,'start':3,'end':5}],'turn':1,'transfer':[[0,1],[1,0]]},{'chains':[[0,1]],'vehicles':1,'transferTime':0}),
 'logistics.fleet':({'travel':travel,'demand':[1,1],'capacity':2,'vehicles':1,'fixed':4},{'total':10,'travelCost':6,'loads':[2]}),
 'logistics.pickup':({'travel':travel,'orders':[3],'capacity':3},{'route':[0,1,2,0],'cost':6,'loads':[0,3,0,0]}),
 'logistics.orienteer':({'travel':travel,'prizes':[3,8],'service':[0,0],'budget':5},{'time':4,'prize':3,'route':[0,1,0],'skipped':[2]}),
 'logistics.no_wait':({'durations':[[2,3],[1,4]]},{'order':[1,0],'starts':[[3,5],[0,1]],'makespan':8}),
 'logistics.jobshop':({'jobs':[[{'machine':0,'duration':2}],[{'machine':0,'duration':3}]]},{'makespan':5}),
 'logistics.newsvendor':({'scenarios':[{'demand':2,'weight':1},{'demand':4,'weight':1}],'price':5,'unit':2,'salvage':0,'shortage':0,'capacity':6},{'order':4,'expectedProfit':7,'expectedLost':0,'expectedSurplus':1,'serviceProbability':1}),
 'logistics.assembly':({'tasks':[{'duration':2,'after':[]},{'duration':3,'after':[0]}],'cycle':3},{'stations':2,'assignments':[[0],[1]],'idle':[1,0]}),
 'logistics.replenish':({'vendors':[{'fee':1,'bands':[{'minimum':1,'maximum':3,'price':2}]}],'demand':3},{'orders':[3],'total':7,'costs':[7]}),
 'logistics.charge':({'legs':[3,2],'stops':[{'limit':4,'duration':3,'setup':1},{'limit':4,'duration':1,'setup':0}],'capacity':4,'initial':3,'reserve':1},{'levels':[3,0,1],'add':[0,3],'time':3}),
 'reconcile.merge':({'base':[['P1','red','6']],'left':[['P1','pink','6']],'right':[['P1','red','8']]},{'merged':[['P1','pink','8']],'deleted':[],'conflicts':[]}),
 'reconcile.columns':({'leftHeaders':['color','size'],'rightHeaders':['size','color'],'left':[['red','S'],['blue','L']],'right':[['S','red'],['L','blue']],'threshold':.9},{'matches':[{'left':0,'right':1,'score':1,'fields':[1,1],'review':False},{'left':1,'right':0,'score':1,'fields':[1,1],'review':False}],'totalScore':2,'unmatchedLeft':[],'unmatchedRight':[]}),
 'reconcile.drift':({'before':[['A'],['A']],'after':[['B'],['B']]},{'columns':[{'column':0,'divergence':1,'totalVariation':1,'added':1,'lost':1}]}),
 'reconcile.dependency_keys':({'rows':[['A','1',''],['A','2','x'],['B','1','x']]},{'keys':[[0,1]],'excluded':[2]}),
 'reconcile.agreement':({'ratings':[['A','A'],['B','B']]},{'alpha':1,'observedDisagreement':0,'expectedDisagreement':2/3,'comparable':2,'disputes':[]}),
 'reconcile.adjudicate':({'ratings':[[True,True],[False,False]],'known':[True,False]},{'probabilities':[1,0],'raters':[{'sensitivity':.75,'specificity':.75},{'sensitivity':.75,'specificity':.75}],'review':[],'converged':True}),
 'reconcile.batches':({'amounts':[2,3,5],'target':5},{'solutions':'2','ambiguous':True,'witness':[0,1],'subtotal':5,'shortfall':0}),
 'reconcile.masks':({'rows':[['A','red'],['A','blue'],['B','red'],['B','blue']],'weights':[4,1],'k':2},{'keep':[0],'utility':4,'minimum':2,'groups':2,'suppressed':[1],'rows':[['A',None],['A',None],['B',None],['B',None]]}),
 'reconcile.splits':({'rows':[['A'],['A'],['B'],['B']],'folds':2},{'assignment':[0,0,1,1],'sizes':[2,2],'components':[[0,1],[2,3]]}),
 'reconcile.scorecard':({'reference':['A','A','B'],'predicted':['X','X','Y']},{'adjustedRand':1,'bcubedPrecision':1,'bcubedRecall':1,'bcubedF1':1,'falseMerges':0,'falseSplits':0,'correctPairs':1,'splitLabels':[],'mergedLabels':[]})
}
def near(a,b):
    if isinstance(b,dict):return isinstance(a,dict) and all(k in a and near(a[k],v) for k,v in b.items())
    if isinstance(b,list):return isinstance(a,list) and len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
    if isinstance(b,(int,float)) and not isinstance(b,bool):return isinstance(a,(int,float)) and math.isclose(a,b,rel_tol=1e-7,abs_tol=1e-8)
    return a==b
def verify(unified=False):
    with tempfile.TemporaryDirectory(prefix='pocket-operations-qa-') as tmp:
        p=None;seq=0;good=bad=artifacts=0
        if unified:p=subprocess.Popen([sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py'),'mcp'],cwd=tmp,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        def rpc(method,params):
            nonlocal seq;seq+=1;p.stdin.write(json.dumps({'jsonrpc':'2.0','id':seq,'method':method,'params':params})+'\n');p.stdin.flush()
            r=json.loads(p.stdout.readline());assert r['id']==seq;return r
        def call(name,args):
            if unified:
                r=rpc('tools/call',{'name':name,'arguments':args})
                return None if 'error' in r else json.loads(r['result']['content'][0]['text'])
            r=subprocess.run(CMD+['call',name],input=json.dumps(args),text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=45,cwd=tmp)
            return None if r.returncode else json.loads(r.stdout)
        def take(name,a,expected):
            nonlocal good,artifacts
            d=call(name,a);assert d and d['validated_output'] is True and d['route']==name and len(d['result_sha256'])==64,(name,d)
            o=d['output'];assert near(o,expected),(name,o,expected)
            assert 'file' not in o
            good+=1
        def reject(name,args):
            nonlocal bad
            assert call(name,args) is None,(name,args);bad+=1
        try:
            expected=json.loads((HERE/'manifest.json').read_text());names={r['name'] for r in expected}
            actual=rpc('tools/list',{})['result']['tools'] if unified else json.loads(subprocess.check_output(CMD+['list'],text=True,cwd=tmp))
            assert [r for r in actual if r['name'] in names]==expected
            assert {'ultra.'+n for n in fixtures}==names
            for n,(args,e) in fixtures.items():
                name='ultra.'+n;take(name,args,e);reject(name,{});reject(name,dict(args,extra=True))
            take('ultra.reconcile.merge',{'base':[['P1','red']],'left':[['P1','blue']],'right':[['P1','green']]},{'merged':[],'deleted':[],'conflicts':[{'key':'P1','reason':'cell','columns':[1]}]})
            take('ultra.reconcile.batches',{'amounts':[2,4],'target':5},{'solutions':'0','ambiguous':False,'witness':[1],'subtotal':4,'shortfall':1})
            for n,args in [
             ('logistics.transship',dict(fixtures['logistics.transship'][0],balance=[4,-3])),
             ('logistics.perishables',dict(fixtures['logistics.perishables'][0],demand=[4,4])),
             ('logistics.roster',dict(fixtures['logistics.roster'][0],rest=9,workers=[{'limit':2,'costs':[1,2]}])),
             ('logistics.duties',dict(fixtures['logistics.duties'][0],transfer=[[1,0],[0,0]])),
             ('logistics.fleet',dict(fixtures['logistics.fleet'][0],capacity=1)),
             ('logistics.pickup',dict(fixtures['logistics.pickup'][0],capacity=2)),
             ('logistics.orienteer',dict(fixtures['logistics.orienteer'][0],service=[0])),
             ('logistics.no_wait',{'durations':[[2,3],[4,5,6]]}),
             ('logistics.newsvendor',dict(fixtures['logistics.newsvendor'][0],salvage=9)),
             ('logistics.assembly',{'tasks':[{'duration':1,'after':[1]},{'duration':1,'after':[0]}],'cycle':3}),
             ('logistics.replenish',dict(fixtures['logistics.replenish'][0],demand=4)),
             ('logistics.charge',dict(fixtures['logistics.charge'][0],reserve=5)),
             ('reconcile.merge',{'base':[['P','a'],['P','b']],'left':[],'right':[]}),
             ('reconcile.columns',dict(fixtures['reconcile.columns'][0],leftHeaders=['same','same'])),
             ('reconcile.drift',{'before':[['a']], 'after':[['b','c']]}),
             ('reconcile.agreement',{'ratings':[['A','A'],['A','A']]}),
             ('reconcile.adjudicate',{'ratings':[[True,True],[False,False]],'known':[None,None]}),
             ('reconcile.masks',dict(fixtures['reconcile.masks'][0],k=5)),
             ('reconcile.splits',dict(fixtures['reconcile.splits'][0],folds=3)),
             ('reconcile.scorecard',{'reference':['A','B'],'predicted':['A']})]:
                reject('ultra.'+n,args)
            excluded={
              'logistics.clearance':{'initial':[1],'exitRates':[1],'horizon':1,'roads':[]},
              'logistics.backups':{'sites':[{'cost':1,'times':[1]}],'zones':[{'limit':1,'required':1}]},
              'reconcile.link':{'left':[['A']],'right':[['A']],'weights':[1],'threshold':1},
              'reconcile.clusters':{'rows':[['A'],['A']],'weights':[1],'threshold':1},
              'reconcile.survivorship':{'rows':[['A'],['B']],'trust':[1,1]},
              'reconcile.thresholds':{'samples':[{'score':1,'matched':True},{'score':0,'matched':False}],'falsePositiveCost':1,'falseNegativeCost':1},
              'reconcile.evidence':{'matches':[[True]],'nonmatches':[[False]],'pairs':[[True]],'prior':.5}
            }
            assert all('ultra.'+n not in {r['name'] for r in actual} for n in excluded)
            for n,args in excluded.items():reject('ultra.'+n,args)
        finally:
            if p:p.stdin.close();p.wait(timeout=20)
        return {'entrypoints':len(fixtures),'positive_calls':good,'refusals':bad,'artifacts':artifacts}
if __name__=='__main__':print(json.dumps(verify('--unified' in sys.argv),indent=2))
