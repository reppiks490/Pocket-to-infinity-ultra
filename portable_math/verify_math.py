"""Independent small numerical examples for the 25 fixed original ULTRA methods."""
import base64,hashlib,json,math,pathlib,subprocess,sys,tempfile,xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parents[1];HERE=ROOT/'portable_math'
CMD=['node','--disable-proto=throw','--max-old-space-size=256',str(HERE/'native_math.mjs')]
fixtures={
 'calculus.jet':({'expression':'x^3','x':2,'order':3},{'derivatives':[8,12,12,6],'coefficients':[8,12,6,1]}),
 'calculus.direction':({'expression':'x^2+3*y^2','x':2,'y':1,'direction':[3,4]},{'value':7,'gradient':[4,6],'xx':2,'yy':6,'mixed':0,'first':7.2,'second':4.56}),
 'calculus.root':({'expression':'x^2-4','start':1,'end':3},{'x':2,'residual':0}),
 'calculus.stationary':({'expression':'(x-1)^2','start':0,'end':2},{'x':1,'value':0,'kind':'minimum','curvature':2}),
 'calculus.system':({'first':'x+y-3','second':'x-y-1','x':0,'y':0},{'x':2,'y':1,'error':0}),
 'calculus.quadrature':({'expression':'x^2','start':0,'end':3},{'value':9}),
 'calculus.area':({'first':'x','second':'1','start':0,'end':2},{'area':1,'signed':0}),
 'calculus.centroid':({'expression':'x','start':0,'end':2},{'area':2,'x':4/3,'y':2/3}),
 'calculus.solid':({'outer':'2','inner':'1','start':0,'end':3},{'volume':9*math.pi,'lateralArea':18*math.pi}),
 'calculus.arc':({'x':'3*t','y':'4*t','start':0,'end':2},{'length':10,'chord':10}),
 'calculus.motion':({'x':'t','y':'t^2','t':0},{'position':[0,0],'velocity':[1,0],'acceleration':[0,2],'speed':1,'curvature':2,'radius':.5,'center':[0,.5]}),
 'calculus.work':({'x':'t','y':'0','start':0,'end':3,'horizontal':'2','vertical':'0'},{'work':6}),
 'calculus.trajectory':({'expression':'2','start':0,'end':2,'initial':1,'intervals':2},{'last':5,'points':[[0,1],[1,3],[2,5]]}),
 'calculus.field':({'expression':'0','start':0,'end':2,'low':-3,'high':3,'seeds':[1,-1]},{'final':[1,-1]}),
 'calculus.descent':({'expression':'x^2+y^2','x':1,'y':2},{'x':0,'y':0,'value':0,'kind':'minimum'}),
 'validation.rolling':({'values':[0,1,2,3,4,5],'initial':3,'horizon':1,'gap':1,'stride':1,'model':'last'},{'origins':[2,3],'targets':[4,5],'actual':[4,5],'predicted':[2,3]}),
 'validation.point':({'actual':[1,3],'predicted':[2,1]},{'errors':[-1,2],'mae':1.5,'rmse':math.sqrt(2.5),'bias':.5,'wape':.75}),
 'validation.paired':({'actual':[1,2,3],'a':[2,2,2],'b':[2,2,2],'lags':1,'loss':'absolute'},{'meanDifference':0,'standardError':0,'normal95':[0,0],'n':3}),
 'validation.conformal':({'errors':[1,2,3,4],'future':[10],'coverage':.6},{'rank':3,'radius':3,'lower':[7],'upper':[13]}),
 'validation.interval':({'actual':[0,2],'lower':[1,1],'upper':[3,3],'coverage':.5},{'coverage':.5,'meanWidth':2,'meanIntervalScore':4,'below':1,'above':0}),
 'validation.reliability':({'events':[0,1],'probabilities':[.25,.75],'bins':2},{'brier':.0625,'absoluteCalibrationError':.25,'bins':[{'bin':0,'n':1,'predicted':.25,'observed':0},{'bin':1,'n':1,'predicted':.75,'observed':1}]}),
 'validation.purge':({'windows':[[0,1],[1,5],[3,4],[5,7],[7,9],[9,12]],'first':3,'width':2,'gap':0},{'folds':[{'train':[0,2],'excluded':[1],'test':[3,4]},{'train':[0,1,2,3],'excluded':[4],'test':[5]}]}),
 'validation.segments':({'values':[1,1,5,5],'minLength':2,'penalty':1},{'loss':1,'changes':[2],'runs':[{'start':0,'endExclusive':2,'level':1,'sse':0},{'start':2,'endExclusive':4,'level':5,'sse':0}]}),
 'validation.intermittent':({'units':[0,4,0,4],'alpha':.2},{'forecast':1.8,'smoothedGap':2,'smoothedSize':4,'arrivals':2}),
 'validation.quantiles':({'actual':[2,4],'levels':[.25,.75],'forecasts':[[1,3],[5,4]]},{'meanLoss':.3125,'byLevel':[.5,.125],'crossingRows':[1]})
}
def near(a,b):
    if isinstance(b,dict):return isinstance(a,dict) and all(k in a and near(a[k],v) for k,v in b.items())
    if isinstance(b,list):return isinstance(a,list) and len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
    if isinstance(b,(int,float)) and not isinstance(b,bool):return isinstance(a,(int,float)) and math.isclose(a,b,rel_tol=1e-7,abs_tol=1e-8)
    return a==b
def verify(unified=False):
    with tempfile.TemporaryDirectory(prefix='pocket-math-qa-') as tmp:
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
            if 'file' in o:
                b=base64.b64decode(o['file']['base64'],validate=True);assert len(b)==d['bytes'] and hashlib.sha256(b).hexdigest()==d['file_sha256']
                e=ET.fromstring(b);assert o['file']['mime']=='image/svg+xml' and e.tag.endswith('svg')
                assert all(not el.tag.endswith('script') and all(not k.lower().startswith('on') and 'href' not in k.lower() and ('url(' not in v or v=='url(#window)') for k,v in el.attrib.items()) for el in e.iter())
                artifacts+=1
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
            take('ultra.validation.point',{'actual':[0,0],'predicted':[1,2]},{'wape':None,'errors':[-1,-2]})
            take('ultra.calculus.jet',{'expression':'sin(x)','x':0,'order':4},{'derivatives':[0,1,0,-1,0]})
            for n,args in [
              ('calculus.jet',{'expression':'1/0','x':0,'order':1}),
              ('calculus.jet',{'expression':'x.y','x':0,'order':1}),
              ('calculus.direction',dict(fixtures['calculus.direction'][0],direction=[0,0])),
              ('calculus.root',{'expression':'x^2+1','start':-1,'end':1}),
              ('calculus.quadrature',{'expression':'x','start':1,'end':0}),
              ('calculus.trajectory',dict(fixtures['calculus.trajectory'][0],intervals=0)),
              ('validation.point',{'actual':[1],'predicted':[1,2]}),
              ('validation.conformal',{'errors':[1],'future':[2],'coverage':.99}),
              ('validation.interval',{'actual':[2],'lower':[3],'upper':[1],'coverage':.5}),
              ('validation.reliability',{'events':[1],'probabilities':[1.2],'bins':2}),
              ('validation.purge',{'windows':[[3,4],[0,1],[7,8]],'first':1,'width':1,'gap':0}),
              ('validation.quantiles',dict(fixtures['validation.quantiles'][0],levels=[.75,.25]))]:
                reject('ultra.'+n,args)
            reject('offline.workflow',{});reject('ultra.logistics.fleet',{})
            return {'entrypoints':25,'actual_positive':good,'refusals':bad,'svg_artifacts':artifacts,'scope':'Exact static existing calculus and forecast-evaluation tools, synthetic numerical controls only'}
        finally:
            if p:p.stdin.close();p.wait(timeout=20);p.stdout.close()
if __name__=='__main__':print(json.dumps(verify('--unified' in sys.argv),indent=2))
