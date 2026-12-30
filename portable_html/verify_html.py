"""Independent exact output and refusal controls for inert HTML methods."""
import hashlib,json,pathlib,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_html'
CLI=[sys.executable,'-I','-B',str(HERE/'native_html.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
manifest=json.loads((HERE/'manifest.json').read_text())
names={x['name'] for x in manifest}
def verify(unified=False):
    with tempfile.TemporaryDirectory(prefix='html-qa-') as tmp:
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
                assert rpc('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'html-fixtures','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
                listed=rpc('tools/list',{})['result']['tools']
            else:listed=json.loads(subprocess.check_output(CLI+['list'],text=True,cwd=tmp))
            assert [x for x in listed if x['name'] in names]==manifest
            s='<h1>α &amp; beta</h1>\n<h3>One <em>detail</em></h3>\n<h2>Second</h2>\n<h2>Third</h2>'
            r=take('html.outline',{'html':s});assert r['source_sha256']==hashlib.sha256(s.encode()).hexdigest()
            assert [(v['level'],v['text'],v['line'],v['parent_index']) for v in r['headings']]==[(1,'α & beta',1,None),(3,'One detail',2,0),(2,'Second',3,0),(2,'Third',4,0)]
            r=take('html.outline',{'html':'<p>No headings</p>'});assert not r['headings']
            s='<p>α &amp; <strong> beta</strong><br>line</p>\n<ul><li>Container<ul><li>Leaf</li></ul></li><li>Next</li></ul>\n<pre>  a\n b\n</pre>\n<blockquote><p>Quoted</p></blockquote>'
            r=take('html.text_blocks',{'html':s});assert [(v['tag'],v['text']) for v in r['blocks']]==[('p','α & beta line'),('li','Leaf'),('li','Next'),('pre','  a\n b\n'),('p','Quoted')]
            r=take('html.text_blocks',{'html':'<h1>Title</h1><div>Outside</div>'});assert r['blocks']==[]
            s='<table><caption>Garden &amp; tools</caption><thead><tr><th scope="col">Code</th><th>Value</th></tr></thead><tbody><tr><td>A <em>&lt;B&gt;</em></td><td>0</td></tr><tr><th scope="row">C</th><td></td></tr></tbody></table>'
            r=take('html.extract_tables',{'html':s});t=r['tables'][0];assert t['caption']=='Garden & tools' and t['header']==['Code','Value'] and t['width']==2
            assert t['rows']==[['A <B>','0'],['C','']] and t['cell_tags']==[['th','th'],['td','td'],['th','td']] and t['row_groups']==['thead','tbody','tbody']
            r=take('html.extract_tables',{'html':'<table><tr><td>A</td></tr></table><table><tr><th>X</th></tr></table>'});assert len(r['tables'])==2 and r['tables'][0]['header'] is None and r['tables'][1]['rows']==[]
            r=take('html.extract_tables',{'html':'<p>None</p>'});assert r['tables']==[]
            s='<!doctype html><html lang="en"><head><title>Report</title></head><body><main><h1>Title</h1><h3>Detail</h3><img src="garden.png" alt="Garden"><img alt=""><img><footer>End</footer></main></body></html>'
            r=take('html.document_metadata',{'html':s})
            assert r['title_values']==['Report'] and r['html_lang_values']==['en'] and r['h1_count']==1 and r['heading_gaps']==[{'index':1,'from':1,'to':3}]
            assert [x['alt_status'] for x in r['images']]==['present','empty','missing'] and r['explicit_landmark_counts']=={'main':1,'footer':1}
            r=take('html.document_metadata',{'html':'<p>Fragment</p>'});assert r['title_values']==[] and r['html_lang_values']==[] and r['h1_count']==0
            spec={'title':'A & B <sample>','subtitle':'Literal "notes"','sections':[{'heading':'One','paragraphs':['A < B & C'], 'bullets':['one','two'], 'table':{'caption':'Cells','headers':['Name','Count'],'rows':[['A & B','0'],['<sample>','']]}},{'heading':'Two','paragraphs':[],'bullets':[]}]}
            r=take('html.report_create',spec);h=r['html'];assert r['sha256']==hashlib.sha256(h.encode()).hexdigest() and r['bytes']==len(h.encode()) and r['section_count']==2 and r['table_body_row_count']==2
            assert '&lt;sample&gt;' in h and '<sample>' not in h and '&quot;notes&quot;' in h
            q=take('html.outline',{'html':h});assert [x['text'] for x in q['headings']]==[spec['title'],'One','Two']
            q=take('html.text_blocks',{'html':h});assert [x['text'] for x in q['blocks']]==['Literal "notes"','A < B & C','one','two']
            q=take('html.extract_tables',{'html':h});assert q['tables'][0]['header']==['Name','Count'] and q['tables'][0]['rows']==spec['sections'][0]['table']['rows']
            q=take('html.document_metadata',{'html':h});assert q['heading_levels']==[1,2,2] and q['title_values']==[spec['title']] and q['images']==[]
            assert used==names
            for n in names:reject(n,{'extra':True})
            for n,a in [
                ('html.outline',{'html':'<h1>unclosed'}),('html.outline',{'html':'<h1><em>x</h1></em>'}),('html.outline',{'html':'<h1 id="a" id="b">x</h1>'}),('html.outline',{'html':'<unsupported>x</unsupported>'}),
                ('html.text_blocks',{'html':'<p style="color:red">x</p>'}),('html.text_blocks',{'html':'<p/>'}),('html.text_blocks',{'html':'x'*100001}),('html.text_blocks',{'html':'<div>'*34+'</div>'*34}),
                ('html.extract_tables',{'html':'<table><tr><td>A</td><td>B</td></tr><tr><td>C</td></tr></table>'}),('html.extract_tables',{'html':'<table><tr><td colspan="2">x</td></tr></table>'}),('html.extract_tables',{'html':'<table><tr><td><table><tr><td>x</td></tr></table></td></tr></table>'}),('html.extract_tables',{'html':'<table>text<tr><td>x</td></tr></table>'}),('html.extract_tables',{'html':'<table><tbody><p>x</p></tbody></table>'}),('html.extract_tables',{'html':'<table></table>'}),
                ('html.document_metadata',{'html':'<!doctype other><h1>x</h1>'}),('html.document_metadata',{'html':'<img alt>'}),('html.document_metadata',{'html':'<h1>x</h1></br>'}),
                ('html.report_create',{'title':'','sections':[]}),('html.report_create',{'title':'x','sections':[{'heading':'a','paragraphs':[],'bullets':[],'table':{'caption':'x','headers':['a','b'],'rows':[['1']]}}]}),('html.report_create',{'title':'x','sections':[{'heading':'a','paragraphs':[],'bullets':[],'link':'x'}]}),('html.report_create',{'title':'x','sections':[{'heading':'a','paragraphs':[1],'bullets':[]}]}),('unknown',{})]:
                reject(n,a)
            if unified:assert rpc('ping',{})['result']=={}
        finally:
            if p:p.stdin.close();p.wait(timeout=20)
        return {'entrypoints':len(names),'positive_calls':good,'refusals':bad,'scope':'Restricted static supplied HTML; explicit heading/block/table metadata and inert escaped composite reports'}
if __name__=='__main__':print(json.dumps(verify('--unified' in sys.argv),indent=2))
