"""Actual supplied markup -> data summary -> inert HTML + editable Word handoff."""
import base64,hashlib,io,json,pathlib,subprocess,sys,tempfile
from docx import Document
from lxml import html as lx
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_html'
CLI=[sys.executable,'-I','-B',str(HERE/'native_html.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
with tempfile.TemporaryDirectory(prefix='pocket-static-report-') as tmp:
    bad=[b'{"html":"a","html":"b"}',b'{"html":"a","\\u0068tml":"b"}',b'{"html":"\xff"}',b'{"html":NaN}',b' '*400001,b'{"html":"a","__proto__":{}}']
    for a in bad:
        r=subprocess.run(CLI+['call','html.outline'],input=a,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=tmp,timeout=10)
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
            assert ask('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'html-task-qa','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
            listed=ask('tools/list',{})['result']['tools'];expected=[r for g in json.loads((ROOT/'portable_unified/manifest.json').read_text()).values() for r in g];assert listed==expected and len(listed)>=195
            source='<!doctype html><html lang="en"><head><title>Garden inventory</title></head><body><main><h1>Garden inventory</h1><h3>Trial notes</h3><p>Counted seed packets &amp; trays.</p><img alt=""><table><caption>Counts</caption><thead><tr><th>Zone</th><th>Units</th></tr></thead><tbody><tr><td>North</td><td>4</td></tr><tr><td>South</td><td>0</td></tr><tr><td>North</td><td>3</td></tr></tbody></table></main></body></html>'
            outline=take('html.outline',{'html':source});blocks=take('html.text_blocks',{'html':source});meta=take('html.document_metadata',{'html':source});table=take('html.extract_tables',{'html':source})
            assert [x['text'] for x in outline['headings']]==['Garden inventory','Trial notes'] and blocks['blocks'][0]['text']=='Counted seed packets & trays.'
            assert meta['heading_gaps']==[{'index':1,'from':1,'to':3}] and meta['images'][0]['alt_status']=='empty'
            assert all(x['source_sha256']==hashlib.sha256(source.encode()).hexdigest() for x in (outline,blocks,meta,table))
            t=table['tables'][0];assert t['header']==['Zone','Units'] and t['rows']==[['North','4'],['South','0'],['North','3']]
            data={'headers':t['header'],'rows':[[r[0],int(r[1])] for r in t['rows']]}
            summary=take('table.group_summary',{'table':data,'group_by':['Zone'],'measure':'Units'})
            assert [(g['key'][0],g['sum'],g['missing']) for g in summary['groups']]==[('North',7,0),('South',0,0)]
            rows=[[g['key'][0],str(g['sum']),str(g['missing'])] for g in summary['groups']]
            spec={'title':'Garden inventory review','subtitle':'Derived from supplied synthetic markup','sections':[{'heading':'Source note','paragraphs':[blocks['blocks'][0]['text']],'bullets':['Heading order adjusted in this new report.','Source image has empty alt; decorative intent not inferred.']},{'heading':'Reconciled counts','paragraphs':[],'bullets':[],'table':{'caption':'Units by zone','headers':['Zone','Units','Missing'],'rows':rows}}]}
            artifact=take('html.report_create',spec);markup=artifact['html'];assert hashlib.sha256(markup.encode()).hexdigest()==artifact['sha256']
            # Independent HTML parser on the generated, inert document only.
            doc=lx.fromstring(markup.encode('utf8'),parser=lx.HTMLParser(no_network=True))
            assert doc.xpath('//h1/text()')==[spec['title']] and doc.xpath('//h2/text()')==['Source note','Reconciled counts']
            assert not doc.xpath('//script|//iframe|//link|//img|//a|//form')
            assert [[c.text_content() for c in tr] for tr in doc.xpath('//table/thead/tr|//table/tbody/tr')]==[['Zone','Units','Missing'],*rows]
            readback=take('html.extract_tables',{'html':markup});assert readback['tables'][0]['rows']==rows
            remeta=take('html.document_metadata',{'html':markup});assert remeta['heading_levels']==[1,2,2] and not remeta['heading_gaps']
            word=take('pocket_native_docx_table',{'title':spec['title'],'headers':['Zone','Units','Missing'],'rows':rows})
            blob=base64.b64decode(word['data_base64'],validate=True);assert len(blob)==word['bytes'] and hashlib.sha256(blob).hexdigest()==word['sha256']
            w=Document(io.BytesIO(blob));assert [[c.text for c in r.cells] for r in w.tables[0].rows]==[['Zone','Units','Missing'],*rows]
            r=ask('tools/call',{'name':'html.extract_tables','arguments':{'html':'<table><tr><td colspan="2">x</td></tr></table>'}});assert 'error' in r;refused+=1
            p.stdin.write('{"jsonrpc":"2.0","id":999,"method":"tools/call","params":{"name":"html.outline","arguments":{"html":"a","html":"b"}}}\n');p.stdin.flush();assert json.loads(p.stdout.readline())['error']['code']==-32700;refused+=1
            assert ask('ping',{})['result']=={}
            print(json.dumps({'distinct_routes':len(used),'positive_calls':good,'direct_transport_refusals':len(bad),'unified_refusals':refused,'html_artifact_readbacks':1,'docx_readbacks':1,'verified_rows':rows,'source_sha256':outline['source_sha256'],'html_sha256':artifact['sha256'],'scope':'Synthetic restricted markup to grouped data, inert semantic HTML and actual editable Word table; independent parser and exact cells.'},indent=2))
        finally:p.stdin.close();p.wait(timeout=20)
