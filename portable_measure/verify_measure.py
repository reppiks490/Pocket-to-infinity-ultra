"""Independent known numerical outputs and bounded refusal controls."""
import json,pathlib,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_measure'
CLI=[sys.executable,'-I','-B',str(HERE/'native_measure.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
manifest=json.loads((HERE/'manifest.json').read_text())
names={x['name'] for x in manifest}
def verify(unified=False):
    with tempfile.TemporaryDirectory(prefix='measure-qa-') as tmp:
        p=None;seq=good=bad=0;used=set()
        if unified:p=subprocess.Popen(GATE+['mcp'],cwd=tmp,stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        def rpc(m,a):
            nonlocal seq
            seq+=1;p.stdin.write(json.dumps({'jsonrpc':'2.0','id':seq,'method':m,'params':a})+'\n');p.stdin.flush()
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
        def expect(r,num,den,disp):assert r=={'numerator':str(num),'denominator':str(den),'display':disp},r
        def cv(v,s,t,p):return take('measure.convert',{'value':v,'from_unit':s,'to_unit':t,'places':p})
        try:
            if unified:
                assert rpc('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'measure-fixtures','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
                listed=rpc('tools/list',{})['result']['tools']
            else:listed=json.loads(subprocess.check_output(CLI+['list'],text=True,cwd=tmp))
            assert [x for x in listed if x['name'] in names]==manifest
            expect(cv('1','in','mm',2)['converted'],127,5,'25.40')
            expect(cv('1','lb','kg',8)['converted'],45359237,100000000,'0.45359237')
            expect(cv('1','in2','cm2',4)['converted'],16129,2500,'6.4516')
            expect(cv('1','m3','L',0)['converted'],1000,1,'1000')
            expect(cv('32','F','C',2)['converted'],0,1,'0.00')
            expect(cv('-40','C','F',2)['converted'],-40,1,'-40.00')
            expect(cv('1','delta_C','delta_F',2)['converted'],9,5,'1.80')
            expect(cv('1','m','ft',6)['converted'],1250,381,'3.280840')
            expect(cv('0.5','s','s',0)['converted'],1,2,'0')
            expect(cv('-1.5','s','s',0)['converted'],-3,2,'-2')
            items=[{'value':'1','unit':'m'},{'value':'50','unit':'cm'},{'value':'0','unit':'mm'},{'value':None,'unit':'in'}]
            r=take('measure.summarize',{'items':items,'to_unit':'cm','places':2})
            assert (r['count'],r['missing'])==(3,1);expect(r['sum'],150,1,'150.00');expect(r['mean'],50,1,'50.00');expect(r['min'],0,1,'0.00');expect(r['max'],100,1,'100.00')
            r=take('measure.summarize',{'items':[{'value':'32','unit':'F'},{'value':'10','unit':'C'}],'to_unit':'C','places':1})
            assert r['sum'] is None;expect(r['mean'],5,1,'5.0')
            r=take('measure.summarize',{'items':[{'value':None,'unit':'mg'}],'to_unit':'kg','places':4});assert r['count']==0 and r['missing']==1 and all(r[k] is None for k in ('sum','mean','min','max'))
            r=take('measure.independent_sum',{'items':[{'value':'10','standard_uncertainty':'0.3','unit':'cm'},{'value':'50','standard_uncertainty':'4','unit':'mm'}],'to_unit':'mm','places':3})
            expect(r['sum'],150,1,'150.000');assert r['variance_exact']=={'numerator':'25','denominator':'1'};expect(r['standard_uncertainty_exact'],5,1,'5.000')
            r=take('measure.independent_sum',{'items':[{'value':'1','standard_uncertainty':'1','unit':'g'}]*2,'to_unit':'g','places':4})
            assert r['variance_exact']=={'numerator':'2','denominator':'1'} and r['standard_uncertainty_exact'] is None and r['standard_uncertainty_display']=='1.4142'
            r=take('measure.independent_sum',{'items':[{'value':'0','standard_uncertainty':'2.5','unit':'mm'}],'to_unit':'mm','places':0});assert r['standard_uncertainty_display']=='2'
            r=take('measure.significant_round',{'value':'999.5','digits':3});assert r['decimal_display']=='1000' and r['scientific_display']=='1.00E+3'
            r=take('measure.significant_round',{'value':'0.0012345','digits':3});assert r['scientific_display']=='1.23E-3'
            r=take('measure.significant_round',{'value':'1.245','digits':3});assert r['decimal_display']=='1.24'
            r=take('measure.significant_round',{'value':'-1.255','digits':3});assert r['decimal_display']=='-1.26'
            r=take('measure.significant_round',{'value':'0','digits':3});assert r['scientific_display']=='0.00E+0'
            items=[{'value':'100','half_width':'3','unit':'mm'},{'value':'10','half_width':'0.1','unit':'cm'},{'value':'9','half_width':'0.2','unit':'cm'},{'value':'102','half_width':'0','unit':'mm'}]
            r=take('measure.tolerance_check',{'items':items,'to_unit':'mm','lower':'98','upper':'102','places':2});assert r['counts']=={'within':2,'outside':1,'overlaps_boundary':1} and [x['status'] for x in r['items']]==['overlaps_boundary','within','outside','within']
            expect(r['items'][0]['interval_lower'],97,1,'97.00');expect(r['items'][0]['interval_upper'],103,1,'103.00')
            r=take('measure.tolerance_check',{'items':[{'value':'32','half_width':'1.8','unit':'F'}],'to_unit':'C','lower':'-1','upper':'1','places':1});assert r['items'][0]['status']=='within';expect(r['items'][0]['interval_lower'],-1,1,'-1.0');expect(r['items'][0]['interval_upper'],1,1,'1.0')
            r=take('measure.tolerance_check',{'items':[{'value':'102.0001','half_width':'0','unit':'mm'}],'to_unit':'mm','lower':'98','upper':'102','places':0});assert r['items'][0]['status']=='outside' and r['items'][0]['nominal']['display']=='102'
            r=take('measure.scale_drawing',{'actual_length':'2.5','actual_unit':'m','drawing_unit':'cm','drawing_parts':1,'actual_parts':50,'places':2});expect(r['drawing_length'],5,1,'5.00')
            r=take('measure.scale_drawing',{'actual_length':'2','actual_unit':'in','drawing_unit':'mm','drawing_parts':2,'actual_parts':4,'places':2});assert r['scale']=={'drawing_parts':1,'actual_parts':2};expect(r['drawing_length'],127,5,'25.40')
            assert used==names
            for n in names:reject(n,{'extra':True})
            conv={'value':'1','from_unit':'m','to_unit':'cm','places':2}
            for n,a in [
                ('measure.convert',{**conv,'from_unit':'kg'}),('measure.convert',{**conv,'value':1.1}),('measure.convert',{**conv,'value':'1e3'}),('measure.convert',{**conv,'value':'01'}),('measure.convert',{**conv,'value':'NaN'}),('measure.convert',{**conv,'places':True}),('measure.convert',{**conv,'places':13}),('measure.convert',{**conv,'value':'1000000000000'}),('measure.convert',{**conv,'from_unit':'C','to_unit':'K','value':'-274'}),('measure.convert',{**conv,'from_unit':'C','to_unit':'delta_C'}),
                ('measure.summarize',{'items':[],'to_unit':'mm','places':1}),('measure.summarize',{'items':[{'value':None,'unit':'kg'}],'to_unit':'mm','places':1}),('measure.summarize',{'items':[{'value':'0','unit':'mm'}]*1001,'to_unit':'mm','places':1}),
                ('measure.independent_sum',{'items':[{'value':'1','standard_uncertainty':'-1','unit':'g'}],'to_unit':'g','places':1}),('measure.independent_sum',{'items':[{'value':'1','standard_uncertainty':'1','unit':'C'}],'to_unit':'C','places':1}),
                ('measure.significant_round',{'value':'1','digits':0}),('measure.significant_round',{'value':'0.0000000000001','digits':3}),('measure.significant_round',{'value':'1','digits':True}),
                ('measure.tolerance_check',{'items':[{'value':'1','half_width':'-1','unit':'mm'}],'to_unit':'mm','lower':'0','upper':'2','places':1}),('measure.tolerance_check',{'items':[{'value':'1','half_width':'0','unit':'mm'}],'to_unit':'mm','lower':'2','upper':'0','places':1}),('measure.tolerance_check',{'items':[{'value':'0','half_width':'1','unit':'K'}],'to_unit':'K','lower':'0','upper':'2','places':1}),
                ('measure.scale_drawing',{'actual_length':'1','actual_unit':'m','drawing_unit':'kg','drawing_parts':1,'actual_parts':50,'places':1}),('measure.scale_drawing',{'actual_length':'1','actual_unit':'m','drawing_unit':'cm','drawing_parts':1,'actual_parts':0,'places':1}),('measure.scale_drawing',{'actual_length':'-1','actual_unit':'m','drawing_unit':'cm','drawing_parts':1,'actual_parts':10,'places':1}),('unknown',{})]:
                reject(n,a)
            if unified:assert rpc('ping',{})['result']=={}
        finally:
            if p:p.stdin.close();p.wait(timeout=20)
        return {'entrypoints':len(names),'positive_calls':good,'refusals':bad,'scope':'Exact bounded decimal-string rational conversions, missing values, uncertainty, significant digits, tolerance and drawing scale, synthetic ordinary measurements'}
if __name__=='__main__':print(json.dumps(verify('--unified' in sys.argv),indent=2))
