"""Exact known outputs and fail-closed controls for offline utilities."""
import hashlib,json,pathlib,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_utilities'
CLI=[sys.executable,'-I','-B',str(HERE/'native_utility.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
manifest=json.loads((HERE/'manifest.json').read_text())
names={x['name'] for x in manifest}
def verify(unified=False):
    with tempfile.TemporaryDirectory(prefix='utility-qa-') as tmp:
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
                assert rpc('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'utility-fixtures','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
                listed=rpc('tools/list',{})['result']['tools']
            else:listed=json.loads(subprocess.check_output(CLI+['list'],text=True,cwd=tmp))
            assert [x for x in listed if x['name'] in names]==manifest
            R='text.reading_estimate';A='text.ari_readability';U='text.unicode_inventory';B='math.integer_base_convert';E='math.integer_to_english';C='math.combinatorics_counts';F='text.literal_case_format'
            s='A small box. Two lids.'
            r=take(R,{'text':s,'words_per_minute':200});assert r=={'word_count':5,'words_per_minute':200,'seconds_exact':{'numerator':3,'denominator':2},'seconds_rounded_up':2,'estimate_only':True}
            assert take(R,{'text':'  ...','words_per_minute':60})['seconds_rounded_up']==0
            assert take(R,{'text':"it's blue-green; A_B 42",'words_per_minute':120})['word_count']==6
            z=take(A,{'text':s});assert z['characters_alnum']==16 and z['words']==5 and z['sentence_like_chunks']==2 and z['ari_exact']=={'numerator':-1277,'denominator':250} and z['ari_estimate']==-5.11
            assert take(A,{'text':'Single wordless punctuation? Okay! ...'})['sentence_like_chunks']==2
            # Exact codepoint distinctions, including composed and decomposed accented characters.
            z=take(U,{'text':'Aé é🙂A'});assert z['codepoint_count']==7 and z['unique_codepoints']==6 and not z['normalization_applied']
            assert [(i['codepoint'],i['category'],i['count']) for i in z['items']]==[('U+0020','Zs',1),('U+0041','Lu',2),('U+0065','Ll',1),('U+00E9','Ll',1),('U+0301','Mn',1),('U+1F642','So',1)]
            assert take(U,{'text':'\n'})['items'][0]['name'] is None
            assert take(U,{'text':''})['items']==[]
            def b(v,f,t):return {'value':v,'from_base':f,'to_base':t}
            assert take(B,b('-ff',16,2))['converted']=='-11111111'
            assert take(B,b('ZZ',36,10))['converted']=='1295'
            assert take(B,b('0',2,36))['converted']=='0'
            assert take(B,b('1'*128,2,16))['converted']=='F'*32
            assert take(B,b('1295',10,36))['converted']=='ZZ'
            for n,w in [(0,'zero'),(-100001,'minus one hundred thousand one'),(19,'nineteen'),(21,'twenty-one'),(1000000001,'one billion one'),(999999999999,'nine hundred ninety-nine billion nine hundred ninety-nine million nine hundred ninety-nine thousand nine hundred ninety-nine')]:
                assert take(E,{'integer':n})['words']==w
            assert take(C,{'n':5,'k':3})=={'n':5,'k':3,'combinations_exact':'10','permutations_exact':'60','factorial_n_exact':'120'}
            assert take(C,{'n':0,'k':0})['factorial_n_exact']=='1'
            assert take(C,{'n':100,'k':50})['combinations_exact']=='100891344545564193334812497256'
            for style,expected in [('snake','sample_box_2d'),('kebab','sample-box-2d'),('camel','sampleBox2d'),('pascal','SampleBox2d'),('title','Sample Box 2d'),('upper_snake','SAMPLE_BOX_2D')]:
                # Keep each explicit token alphabetic first; digit-suffixed test below.
                w=take(F,{'words':['Sample','BOX','D2'],'style':style})
                fix={'snake':'sample_box_d2','kebab':'sample-box-d2','camel':'sampleBoxD2','pascal':'SampleBoxD2','title':'Sample Box D2','upper_snake':'SAMPLE_BOX_D2'}[style]
                assert w['formatted']==fix
            assert used==names
            for n in names:reject(n,{'extra':True})
            for n,a in [(R,{'text':'a','words_per_minute':0}),(R,{'text':'x'*20001,'words_per_minute':200}),(R,{'text':'a','words_per_minute':True}),(A,{'text':'...'}),(A,{'text':[]}),
                (U,{'text':'a'*4097}),(U,{'text':''.join(chr(i+1000) for i in range(257))}),
                (B,b('-0',10,16)),(B,b('01',10,2)),(B,b('0xFF',16,10)),(B,b('2',2,10)),(B,b('1_2',10,2)),(B,b('1',1,10)),(B,b('1',10,37)),(B,b('1'*129,2,10)),(B,b('Ｆ',16,10)),
                (E,{'integer':1000000000000}),(E,{'integer':True}),(E,{'integer':1.2}),(C,{'n':5,'k':6}),(C,{'n':501,'k':0}),(C,{'n':0,'k':-1}),(F,{'words':['two words'],'style':'camel'}),(F,{'words':['','','x'],'style':'snake'}),(F,{'words':['A'],'style':'unknown'}),(F,{'words':['2d'],'style':'snake'}),('unknown',{})]:reject(n,a)
            if unified:assert rpc('ping',{})['result']=={}
        finally:
            if p:p.stdin.close();p.wait(timeout=20)
        return {'entrypoints':len(names),'positive_calls':good,'refusals':bad,'scope':'Original offline utility calculations; exact known outputs and refusal checks'}
if __name__=='__main__':print(json.dumps(verify('--unified' in sys.argv),indent=2))
