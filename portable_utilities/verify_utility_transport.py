"""Combined offline utility handout to editable XLSX."""
import base64,hashlib,io,json,pathlib,subprocess,sys,tempfile
from openpyxl import load_workbook
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_utilities'
CLI=[sys.executable,'-I','-B',str(HERE/'native_utility.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
with tempfile.TemporaryDirectory(prefix='pocket-utility-report-') as tmp:
    bad=[b'{"value":"1","value":"2"}',b'{"value":"1","\\u0076alue":"2"}',b'{"value":"\xff"}',b'{"value":NaN}',b' '*400001,b'{"value":"1","__proto__":{}}']
    for a in bad:
        r=subprocess.run(CLI+['call','text.reading_estimate'],input=a,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=tmp,timeout=10)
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
            assert ask('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'utility-task-qa','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
            listed=ask('tools/list',{})['result']['tools'];full=[r for v in json.loads((ROOT/'portable_unified/manifest.json').read_text()).values() for r in v];assert listed==full and len(listed)>=226
            passage='A small box. Two lids.'
            read=take('text.reading_estimate',{'text':passage,'words_per_minute':200})
            ari=take('text.ari_readability',{'text':passage})
            unicode=take('text.unicode_inventory',{'text':'Aé é🙂A'})
            bases=take('math.integer_base_convert',{'value':'FF','from_base':16,'to_base':10})
            english=take('math.integer_to_english',{'integer':int(bases['converted'])})
            comb=take('math.combinatorics_counts',{'n':5,'k':3})
            name=take('text.literal_case_format',{'words':['Study','Box'],'style':'snake'})
            assert name['formatted']=='study_box' and english['words']=='two hundred fifty-five'
            assert read['seconds_exact']=={'numerator':3,'denominator':2} and ari['ari_exact']=={'numerator':-1277,'denominator':250}
            rows=[['Learning exercise','Result'],['Label',name['formatted']],['Words',read['word_count']],['Reading seconds up',read['seconds_rounded_up']],['ARI estimate',ari['ari_estimate']],['Hex FF in decimal',bases['converted']],['Number in words',english['words']],['Choose 3 of 5',comb['combinations_exact']],['Ordered selections',comb['permutations_exact']]]
            symbols=[['Codepoint','Category','Count']]+[[x['codepoint'],x['category'],x['count']] for x in unicode['items']]
            assert rows==[['Learning exercise','Result'],['Label','study_box'],['Words',5],['Reading seconds up',2],['ARI estimate',-5.11],['Hex FF in decimal','255'],['Number in words','two hundred fifty-five'],['Choose 3 of 5','10'],['Ordered selections','60']]
            assert symbols[-1]==['U+1F642','So',1]
            book=take('pocket_native_workbook',{'sheets':[{'name':'Exercises','rows':rows},{'name':'Codepoints','rows':symbols}]})
            blob=base64.b64decode(book['data_base64'],validate=True);assert len(blob)==book['bytes'] and hashlib.sha256(blob).hexdigest()==book['sha256']
            w=load_workbook(io.BytesIO(blob));assert w.sheetnames==['Exercises','Codepoints'];assert [list(r) for r in w['Exercises'].values]==rows and [list(r) for r in w['Codepoints'].values]==symbols;w.close()
            r=ask('tools/call',{'name':'math.integer_base_convert','arguments':{'value':'01','from_base':10,'to_base':16}});assert 'error' in r;refused+=1
            p.stdin.write('{"jsonrpc":"2.0","id":999,"method":"tools/call","params":{"name":"text.reading_estimate","arguments":{"text":"A","text":"B","words_per_minute":200}}}\n');p.stdin.flush();assert json.loads(p.stdout.readline())['error']['code']==-32700;refused+=1
            assert ask('ping',{})['result']=={}
            print(json.dumps({'distinct_routes':len(used),'positive_calls':good,'direct_transport_refusals':len(bad),'unified_refusals':refused,'workbook_readbacks':1,'exercise_rows':rows,'codepoint_rows':symbols,'scope':'Synthetic classroom text and exact-number utility examples to actual editable workbook. No provider invocation, account or hosted activation.'},indent=2))
        finally:p.stdin.close();p.wait(timeout=20)
