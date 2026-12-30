"""Independent actual CLI/MCP checks for seven bounded text operations."""
import hashlib,json,pathlib,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_text'
CLI=[sys.executable,'-I','-B',str(HERE/'native_text.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
manifest=json.loads((HERE/'manifest.json').read_text())
names={x['name'] for x in manifest}
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def verify(unified=False):
    with tempfile.TemporaryDirectory(prefix='pocket-text-qa-') as tmp:
        p=None;seq=good=bad=0;used=set()
        if unified:p=subprocess.Popen(GATE+['mcp'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,cwd=tmp)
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
        def source(r,s):assert r['source_sha256']==sha(s) and r['offset_unit']=='unicode_codepoint'
        try:
            if unified:
                assert rpc('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'text-fixtures','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
                listed=rpc('tools/list',{})['result']['tools']
            else:listed=json.loads(subprocess.check_output(CLI+['list'],text=True,cwd=tmp))
            assert [x for x in listed if x['name'] in names]==manifest
            s='α first\r\ncontinued\r\n\r\n \t\r\nBeta\n\nlast'
            r=take('text.paragraph_spans',{'text':s});source(r,s)
            assert [x['text'] for x in r['paragraphs']]==['α first\r\ncontinued','Beta','last']
            assert [(x['line_start'],x['line_end']) for x in r['paragraphs']]==[(1,2),(5,5),(7,7)]
            assert all(s[x['start']:x['end']]==x['text'] for x in r['paragraphs'])
            r=take('text.paragraph_spans',{'text':'\n \t\r\n'});assert not r['paragraphs']
            s='🌱 Alpha '+('word '*30)+'END'
            r=take('text.segment_chunks',{'text':s,'max_chars':32});source(r,s)
            assert ''.join(x['text'] for x in r['chunks'])==s
            assert all(x['end']-x['start']<=32 and s[x['start']:x['end']]==x['text'] for x in r['chunks'])
            assert all(a['end']==b['start'] for a,b in zip(r['chunks'],r['chunks'][1:]))
            assert r['chunks'][0]['start']==0 and r['chunks'][-1]['end']==len(s)
            r=take('text.segment_chunks',{'text':'','max_chars':32});assert r['chunks']==[]
            r=take('text.segment_chunks',{'text':'x'*65,'max_chars':32});assert [len(x['text']) for x in r['chunks']]==[32,32,1]
            s='🌱 banana rose rose'
            qs=[{'id':'1','quote':'banana','start':None},{'id':'2','quote':'ana','start':None},{'id':'3','quote':'rose','start':9},{'id':'4','quote':'rose','start':0},{'id':'5','quote':'absent','start':None}]
            r=take('text.verify_quotes',{'text':s,'quotes':qs});source(r,s)
            assert [q['status'] for q in r['quotes']]==['UNIQUE_EXACT','AMBIGUOUS','EXACT_AT_OFFSET','OFFSET_MISMATCH','NOT_FOUND']
            assert r['quotes'][0]['start']==2 and r['quotes'][0]['end']==8
            assert r['quotes'][1]['positions']==[3,5] and r['quotes'][1]['start'] is None
            assert r['quotes'][2]['start']==9 and r['quotes'][2]['end']==13
            assert all(r['quotes'][i]['quote_sha256']==sha(q['quote']) for i,q in enumerate(qs))
            r=take('text.verify_quotes',{'text':'a'*103,'quotes':[{'id':'a','quote':'a','start':None}]})
            assert r['quotes'][0]['match_count']==101 and r['quotes'][0]['match_count_is_lower_bound'] and len(r['quotes'][0]['positions'])==100
            s='alpha beta alpha\n\nbeta\n\nalpha x\n\nnoise'
            r=take('text.rank_evidence',{'text':s,'query':'ALPHA beta alpha','limit':3});source(r,s)
            assert r['query_terms']==['alpha','beta'] and [x['text'] for x in r['matches']]==['alpha beta alpha','beta','alpha x']
            assert [x['coverage'] for x in r['matches']]==[1,.5,.5] and r['matches'][0]['capped_hits']==3
            assert r['scope']=='LEXICAL_RELEVANCE_NOT_FACTUAL_VERIFICATION'
            r=take('text.rank_evidence',{'text':s,'query':'absent','limit':2});assert r['matches']==[] and r['total_matching_paragraphs']==0
            r=take('text.rank_evidence',{'text':'Straße\n\nSTRASSE','query':'strasse','limit':1});assert [x['text'] for x in r['matches']]==['Straße'] and r['total_matching_paragraphs']==2
            old='A\nB\nC\n';new='A\nX\nC\nD\n'
            r=take('text.diff_lines',{'old':old,'new':new})
            assert r['counts']=={'equal':2,'deleted':1,'inserted':2} and r['old_line_count']==3 and r['new_line_count']==4
            assert ''.join(z for c in r['changes'] for z in c['old_lines'])==old and ''.join(z for c in r['changes'] for z in c['new_lines'])==new
            assert r['old_sha256']==sha(old) and r['new_sha256']==sha(new)
            r=take('text.diff_lines',{'old':'A\r\n','new':'A\n'});assert r['counts']=={'equal':0,'deleted':1,'inserted':1}
            r=take('text.diff_lines',{'old':'','new':''});assert r['changes']==[]
            md='| Name | Value |\n| :--- | ---: |\n| A \\| B | 2 |\n| C | |\n'
            expected={'headers':['Name','Value'],'alignments':['left','right'],'rows':[['A | B','2'],['C','']]}
            assert take('doc.markdown_table_parse',{'markdown':md})==expected
            tab={'headers':['Name|Code','Value'],'alignments':['center','none'],'rows':[['A\\B','[x](y)'],['<literal>','']]}
            r=take('doc.markdown_table_render',tab)
            assert r['sha256']==sha(r['markdown']) and r['row_count']==2 and '\\[' in r['markdown'] and '\\<' in r['markdown']
            assert take('doc.markdown_table_parse',{'markdown':r['markdown']})==tab
            t={'headers':['Only'],'alignments':['none'],'rows':[]}
            r=take('doc.markdown_table_render',t);assert take('doc.markdown_table_parse',{'markdown':r['markdown']})==t
            # Literal punctuation round trip, including backslash before pipe.
            t={'headers':['Punctuation'],'alignments':['left'],'rows':[['a\\|b'],['#*~!&:']]}
            r=take('doc.markdown_table_render',t);assert take('doc.markdown_table_parse',{'markdown':r['markdown']})==t
            assert used==names
            for n in names:reject(n,{'extra':True})
            for n,a in [
              ('text.paragraph_spans',{'text':'x'*100001}),
              ('text.paragraph_spans',{'text':'x\n\n'*501}),
              ('text.segment_chunks',{'text':'x','max_chars':0}),
              ('text.segment_chunks',{'text':'x'*33000,'max_chars':32}),
              ('text.verify_quotes',{'text':'a','quotes':[{'id':'a','quote':'','start':None}]}),
              ('text.verify_quotes',{'text':'a','quotes':[{'id':'a','quote':'a','start':2}]}),
              ('text.verify_quotes',{'text':'a','quotes':[{'id':'a','quote':'a','start':None}]*2}),
              ('text.rank_evidence',{'text':'a','query':'!!!','limit':1}),
              ('text.rank_evidence',{'text':'a','query':'a','limit':21}),
              ('text.rank_evidence',{'text':'a','query':' '.join('x'+str(i) for i in range(33)),'limit':1}),
              ('text.diff_lines',{'old':'x\n'*501,'new':''}),
              ('doc.markdown_table_parse',{'markdown':'| a | b |\n| --- | --- |\n| x |'}),
              ('doc.markdown_table_parse',{'markdown':'| a |\n| -- |'}),
              ('doc.markdown_table_parse',{'markdown':'| a | a |\n| --- | --- |'}),
              ('doc.markdown_table_parse',{'markdown':'| a |\n| --- |\n| x\\q |'}),
              ('doc.markdown_table_parse',{'markdown':'| a |\n| --- |\n| x\\|'}),
              ('doc.markdown_table_render',{'headers':['a'],'alignments':['bad'],'rows':[]}),
              ('doc.markdown_table_render',{'headers':['a'],'alignments':['left'],'rows':[[' x']]}),
              ('doc.markdown_table_render',{'headers':['a'],'alignments':['left'],'rows':[['x\ny']]}),
              ('doc.markdown_table_render',{'headers':['a'],'alignments':['left'],'rows':[['x','y']]}),
              ('unknown',{})]:
                reject(n,a)
            if unified:assert rpc('ping',{})['result']=={}
        finally:
            if p:p.stdin.close();p.wait(timeout=20)
        return {'entrypoints':len(names),'positive_calls':good,'refusals':bad,'scope':'Exact synthetic source offsets, lexical matches, literal line diff and Markdown table round trips'}
if __name__=='__main__':print(json.dumps(verify('--unified' in sys.argv),indent=2))
