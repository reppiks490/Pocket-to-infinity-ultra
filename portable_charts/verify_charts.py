"""Independent outputs, exact artifacts and bounded MCP requests, no network."""
import base64,copy,hashlib,json,pathlib,shutil,statistics,struct,subprocess,tempfile,xml.etree.ElementTree as ET
ROOT=pathlib.Path(__file__).resolve().parent
OPS=json.loads((ROOT/'manifest.json').read_text())
allowed={'svg','title','desc','rect','text','line','g','circle','path','polygon','polyline','ellipse','tspan'}
# Run with Python -I -B, from a clean checkout.
with tempfile.TemporaryDirectory(prefix='pocket-chart-qa-') as t:
    p=subprocess.Popen(['node',str(ROOT/'native_charts.mjs'),'mcp'],cwd=t,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf8')
    seq=0;good=bad=rendered=0
    def ask(method,params):
        global seq
        seq+=1;p.stdin.write(json.dumps(dict(jsonrpc='2.0',id=seq,method=method,params=params))+'\n');p.stdin.flush()
        r=json.loads(p.stdout.readline());assert r['id']==seq, r;return r
    def call(name,args):return ask('tools/call',{'name':name,'arguments':args})
    def reject(name,args):
        global bad
        r=call(name,args);assert 'error' in r,(name,args,r);bad+=1
    def result(name,args):
        global good
        v=call(name,args);assert 'result' in v,(name,v)
        d=json.loads(v['result']['content'][0]['text']);raw=base64.b64decode(d['file']['base64'],validate=True)
        assert hashlib.sha256(raw).hexdigest()==d['sha256'] and len(raw)==d['bytes'] and d['marks']>0
        assert d['file']['mime']=='image/svg+xml' and b'<!DOCTYPE' not in raw and b'<!ENTITY' not in raw
        root=ET.fromstring(raw);assert root.tag=='{http://www.w3.org/2000/svg}svg'
        for el in root.iter():
            assert el.tag.startswith('{http://www.w3.org/2000/svg}') and el.tag.split('}')[-1] in allowed
            assert all(not k.lower().startswith('on') and 'href' not in k.lower() and 'url(' not in val.lower() for k,val in el.attrib.items())
        good+=1
        return d,raw,root
    try:
        ask('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'qa','version':'1'}})
        names={x['name']:x['inputSchema'] for x in ask('tools/list',{})['result']['tools']}
        assert names=={'pocket_native_plot_'+r['id'].split('.')[1]:r['input'] for r in OPS}
        for r in OPS:
            k=r['id'].split('.')[1];n='pocket_native_plot_'+k;a=r['example'];d,raw,root=result(n,a)
            if k=='forest': assert d['crossing']==sum(x['low']<=a['reference']<=x['high'] for x in a['items'])
            elif k=='regression':
                fit=statistics.linear_regression(a['x'],a['y']);assert abs(d['slope']-fit.slope)<1e-9 and abs(d['intercept']-fit.intercept)<1e-9
                assert abs(d['rSquared']-statistics.correlation(a['x'],a['y'])**2)<1e-9
            elif k=='slope': assert d['changes']==[x['after']-x['before'] for x in a['items']]
            elif k=='waterfall': assert d['total']==a['start']+sum(x['value'] for x in a['items'])
            elif k=='pareto':
                ordered=sorted(a['items'],key=lambda x:-x['value']); assert d['order']==[x['label'] for x in ordered]
                total=sum(x['value'] for x in ordered);j=d['to80']; assert sum(x['value'] for x in ordered[:j])>=.8*total>sum(x['value'] for x in ordered[:j-1])
            elif k=='calendar': assert d['daysInYear']==365 and d['total']==sum(x['value'] for x in a['days'])
            elif k=='radar': assert d['profiles']==[statistics.mean(x['values']) for x in a['rows']]
            elif k=='parallel': assert d['minima']==list(map(min,zip(*(x['values'] for x in a['rows'])))) and d['maxima']==list(map(max,zip(*(x['values'] for x in a['rows']))))
            d2,raw2,_=result(n,a);assert raw2==raw and d2==d
            literal='Measurement <A> & "B"'
            _,_,escaped=result(n,dict(a,title=literal));assert any(el.text==literal for el in escaped.iter())
            for invalid in ({},dict(a,extra=True),dict(a,title=''),dict(a,title=42),dict(a,title='x'*55),dict(a,title='bad\x01')):
                reject(n,invalid)
            if shutil.which('inkscape'):
                svg=pathlib.Path(t)/f'{k}.svg';png=svg.with_suffix('.png');svg.write_bytes(raw)
                subprocess.run(['inkscape',str(svg),'--export-type=png','--export-filename='+str(png),'--export-width=540'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15,check=True)
                q=png.read_bytes();assert q[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>I',q[16:20])[0]==540;rendered+=1
        for name,args in [
            ('forest',{'title':'bad interval','reference':0,'items':[{'label':'A','estimate':1,'low':2,'high':3}]}),
            ('regression',{'title':'bad','x':[1,1],'y':[2,3]}),
            ('regression',{'title':'bad','x':[1,2,3],'y':[2,3]}),
            ('slope',{'title':'bad','from':'a','to':'b','items':[{'label':'A','before':0,'after':1},{'label':'A','before':1,'after':0}]}),
            ('waterfall',{'title':'bad','start':True,'items':[{'label':'A','value':1}]}),
            ('pareto',{'title':'bad','items':[{'label':'A','value':0},{'label':'B','value':1}]}),
            ('calendar',{'title':'bad','year':2026,'days':[{'date':'2026-02-29','value':1}]}),
            ('radar',{'title':'bad','columns':['a','b','c'],'rows':[{'label':'A','values':[1,2,4]}],'maximum':3}),
            ('parallel',{'title':'bad','columns':['a','b'],'rows':[{'label':'A','values':[1,2,3]}]}),
        ]:reject('pocket_native_plot_'+name,args)
        reject('unknown_chart',{})
        d,_,_=result('pocket_native_plot_calendar',{'title':'Leap year','year':2024,'days':[{'date':'2024-02-29','value':0}]});assert d['daysInYear']==366 and d['total']==0
        p.stdin.write(' ' * 35000+'\n');p.stdin.flush();assert json.loads(p.stdout.readline())['error']['code']==-32600;bad+=1
        assert ask('ping',{})['result']=={}
        print(json.dumps({'entrypoints':len(names),'actual_positive':good,'refusals':bad,'rendered_png':rendered}))
    finally:p.stdin.close();p.wait(timeout=20);p.stdout.close();p.stderr.close()
