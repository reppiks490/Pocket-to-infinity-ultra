"""Independent small numerical examples for the 28 original ULTRA research and artwork methods."""
import base64,hashlib,json,math,pathlib,subprocess,sys,tempfile,xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parents[1];HERE=ROOT/'portable_research_art'
CMD=['node','--disable-proto=throw','--max-old-space-size=256',str(HERE/'native_research_art.mjs')]

def studies(e,se=1):
    return [{'label':str(i),'effect':x,'se':se} for i,x in enumerate(e)]
def extend(rows,key,vals):return [dict(r,**{key:v}) for r,v in zip(rows,vals)]
z=1.959963984540054
common=studies([1,1,1])
line='M0 0 L12 0'
square=[[0,0],[10,0],[10,10],[0,10]]
network=[{'label':'A-B','from':'A','to':'B','effect':1,'se':1},{'label':'B-C','from':'B','to':'C','effect':2,'se':1},{'label':'A-C','from':'A','to':'C','effect':4,'se':1}]
fixtures={
 'synthesis.paule_mandel':({'studies':studies([0,2,4])},{'effect':2,'tau2':3,'q':2,'df':2,'se':math.sqrt(4/3)}),
 'synthesis.q_profile':({'studies':common},{'q':0,'df':2,'empty':True,'tau2Limits':[]}),
 'synthesis.cumulative':({'studies':studies([0,2])},{'steps':[{'effect':0,'se':1,'q':0},{'effect':1,'se':1/math.sqrt(2),'q':2}]}),
 'synthesis.subgroup':({'studies':extend(studies([0,2,4]),'group',['A','A','B'])},{'q':8,'within':2,'between':6,'df':1}),
 'synthesis.moderator':({'studies':extend(studies([1,3,5,7]),'moderator',[0,1,2,3]),'tau2':0},{'slope':2,'intercept':1,'se':1/math.sqrt(5),'q':0,'df':2}),
 'synthesis.egger':({'studies':[{'label':str(x),'se':1/x,'effect':(2+3*x+([1,-2,1][x-1] if x<=3 else 0))/x} for x in range(1,11)]},{'intercept':2,'slope':3,'se':math.sqrt(.75*(.1+30.25/82.5)),'df':8}),
 'synthesis.sign_flip':({'studies':studies([1,2,3]),'nullEffect':0},{'effect':2,'extreme':2,'permutations':8,'p':.25}),
 'synthesis.selection':({'studies':studies([2,0]),'direction':'positive','ratios':[1,2,3,4],'target':.5},{'favored':['0'],'tippingRatio':3,'scenarios':[{'effect':1},{'effect':2/3},{'effect':.5},{'effect':.4}]}),
 'synthesis.funnel':({'studies':studies([-3,0,3])},{'center':0,'outside':['0','2']}),
 'synthesis.mantel_haenszel':({'studies':[{'label':str(i),'a':20,'b':10,'c':10,'d':20} for i in range(2)]},{'oddsRatio':4,'logSE':math.sqrt(.15)}),
 'synthesis.correlations':({'studies':[{'label':'a','r':.5,'n':20},{'label':'b','r':.5,'n':20}]},{'r':.5,'q':0,'df':1,'p':1}),
 'synthesis.network':({'studies':network,'reference':'A'},{'comparisons':[{'from':'A','to':'B','effect':4/3,'se':math.sqrt(2/3)},{'from':'A','to':'C','effect':11/3,'se':math.sqrt(2/3)},{'from':'B','to':'C','effect':7/3,'se':math.sqrt(2/3)}],'q':1/3,'df':1}),
 'synthesis.node_split':({'studies':network,'from':'A','to':'C'},{'direct':4,'indirect':3,'difference':1,'se':math.sqrt(3)}),
 'synthesis.correlated':({'studies':studies([1,3]),'correlation':[[1,.5],[.5,1]]},{'effect':2,'se':math.sqrt(.75),'weights':[.5,.5],'q':4}),
 'synthesis.from_intervals':({'studies':[{'label':'a','low':1,'high':3},{'label':'b','low':2,'high':4}],'scale':'additive'},{'studies':[{'label':'a','effect':2,'se':1/z},{'label':'b','effect':3,'se':1/z}],'scale':'additive'}),
 'synthesis.shrinkage':({'studies':studies([1,1]),'priorMean':0,'priorSE':1,'tau2':0,'threshold':2/3},{'mu':2/3,'sd':math.sqrt(1/3),'probabilityAbove':.5}),
 'stroke.inspect':({'curve':'M0 0 L3 4'},{'length':5,'closed':False,'segments':1,'bounds':[0,0,3,4]}),
 'stroke.sample':({'curve':line,'intervals':3},{'points':[[0,0],[4,0],[8,0],[12,0]],'step':4}),
 'stroke.reverse':({'curve':line},{'curve':'M12 0L0 0'}),
 'stroke.split':({'curve':line,'segment':1,'t':.25},{'left':'M0 0L3 0','right':'M3 0L12 0','at':[3,0]}),
 'stroke.smooth':({'points':[[0,0],[5,5],[10,0]],'tension':0},{'segments':2,'curve':'M0 0C0 0 5 5 5 5C5 5 10 0 10 0'}),
 'stroke.simplify':({'points':[[0,0],[5,.1],[10,0]],'tolerance':.2},{'points':[[0,0],[10,0]],'removed':1,'error':.1}),
 'stroke.pressure':({'points':[[0,0],[10,0]],'pressure':[1,1],'diameter':2,'color':'#123456'},{'envelope':[[0,1],[10,1],[10,-1],[0,-1]]}),
 'stroke.hatch':({'boundary':square,'spacing':2,'angle':0},{'distance':50,'lines':[[[0,1],[10,1]],[[10,3],[0,3]],[[0,5],[10,5]],[[10,7],[0,7]],[[0,9],[10,9]]]}),
 'stroke.hpgl':({'paths':[[[0,0],[10,0]],[[10,5],[0,5]]],'millimeters':1},{'paths':2,'width':10,'height':5,'penDown':20,'travel':5}),
 'stroke.dst':({'curve':line,'millimeters':1,'stitch':3},{'width':12,'height':0,'stitches':4}),
 'stroke.weave':({'curve':line,'turns':1,'radius':1,'weight':.1,'colors':['#123456','#abcdef']},{'crossings':2}),
 'stroke.radial':({'curve':line,'repeats':4,'radius':4,'mirror':True,'color':'#123456'},{'copies':8}),
}
def near(a,b):
    if isinstance(b,dict):return isinstance(a,dict) and all(k in a and near(a[k],v) for k,v in b.items())
    if isinstance(b,list):return isinstance(a,list) and len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))
    if isinstance(b,(int,float)) and not isinstance(b,bool):return isinstance(a,(int,float)) and math.isclose(a,b,rel_tol=1e-7,abs_tol=1e-8)
    return a==b
def verify(unified=False):
    with tempfile.TemporaryDirectory(prefix='pocket-research-art-qa-') as tmp:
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
                if o['file']['mime']=='image/svg+xml':
                    e=ET.fromstring(b);assert e.tag.endswith('svg')
                    assert all(not el.tag.endswith('script') and all(not k.lower().startswith('on') and 'href' not in k.lower() and 'url(' not in v for k,v in el.attrib.items()) for el in e.iter())
                elif name=='ultra.stroke.hpgl':
                    assert b==b'IN;PA;SP1;\r\nPU0,200;PD400,200;PU;\r\nPU400,0;PD0,0;PU;\r\nSP0;\r\n'
                elif name=='ultra.stroke.dst':
                    assert len(b)==527 and b[-3:]==bytes([0,0,243]) and b[:512].startswith(b'LA:POCKET')
                    assert b'ST:      4' in b[:512]
                    # Decode balanced ternary X steps independently.
                    def dx(c):
                        return sum(w*((c[i]>>pos&1)-(c[i]>>(pos+1)&1)) for i,pos,w in [(0,0,1),(1,0,3),(0,2,9),(1,2,27),(2,2,81)])
                    assert [dx(b[i:i+3]) for i in range(512,524,3)]==[30]*4
                else:raise AssertionError(name)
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
            take('ultra.stroke.inspect',{'curve':'M0 0 Q2 4 4 0'},{'bounds':[0,0,4,2],'segments':1})
            take('ultra.synthesis.correlated',{'studies':studies([1,3]),'correlation':[[1,0],[0,1]]},{'effect':2,'se':1/math.sqrt(2),'q':2})
            for n,args in [
             ('synthesis.correlated',{'studies':studies([1,3]),'correlation':[[1,1],[1,1]]}),
             ('synthesis.network',{'studies':[network[0],dict(network[1],to='D',**{'from':'C'})],'reference':'A'}),
             ('synthesis.paule_mandel',{'studies':studies([1,2])}),
             ('synthesis.cumulative',{'studies':[dict(common[0]),dict(common[0])]}),
             ('synthesis.from_intervals',{'studies':[{'label':'a','low':-1,'high':2},{'label':'b','low':1,'high':2}],'scale':'ratio'}),
             ('synthesis.selection',dict(fixtures['synthesis.selection'][0],ratios=[1,3,2])),
             ('stroke.inspect',{'curve':'M0 0 A10 10 0 0 1 10 10'}),
             ('stroke.inspect',{'curve':'M0 0 L0 0'}),
             ('stroke.split',dict(fixtures['stroke.split'][0],segment=2)),
             ('stroke.pressure',dict(fixtures['stroke.pressure'][0],color='url(x)')),
             ('stroke.pressure',dict(fixtures['stroke.pressure'][0],pressure=[1,1,1])),
             ('stroke.hatch',dict(fixtures['stroke.hatch'][0],spacing=100)),
             ('stroke.hpgl',dict(fixtures['stroke.hpgl'][0],millimeters=100)),
             ('stroke.weave',dict(fixtures['stroke.weave'][0],colors=['#123456','#123456']))]:
                reject('ultra.'+n,args)
        finally:
            if p:p.stdin.close();p.wait(timeout=20)
        return {'entrypoints':len(fixtures),'positive_calls':good,'refusals':bad,'artifacts':artifacts}
if __name__=='__main__':print(json.dumps(verify('--unified' in sys.argv),indent=2))
