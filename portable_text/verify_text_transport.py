"""End-to-end synthetic evidence report and strict native transport controls."""
import base64,hashlib,io,json,pathlib,subprocess,sys,tempfile,zipfile
import xml.etree.ElementTree as ET
from docx import Document
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_text'
CLI=[sys.executable,'-I','-B',str(HERE/'native_text.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
with tempfile.TemporaryDirectory(prefix='pocket-source-report-') as tmp:
    bad=[b'{"text":"a","text":"b"}',b'{"text":"a","\\u0074ext":"b"}',b'{"text":"\xff"}',b'{"text":NaN}',b' '*400001,b'{"text":"a","__proto__":{}}']
    for arg in bad:
        r=subprocess.run(CLI+['call','text.paragraph_spans'],input=arg,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=tmp,timeout=10)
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
            assert ask('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'text-task-qa','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
            listed=ask('tools/list',{})['result']['tools']
            expected=json.loads((HERE/'manifest.json').read_text());assert [x for x in listed if x['name'] in {r['name'] for r in expected}]==expected
            full=[r for v in json.loads((ROOT/'portable_unified/manifest.json').read_text()).values() for r in v]
            assert listed==full and len(listed)>=179
            notes='Trial A: soil moisture increased by 4 points.\r\n\r\nTrial B: soil moisture stayed unchanged.\r\n\r\nThe equipment inventory was complete.'
            ps=take('text.paragraph_spans',{'text':notes});assert len(ps['paragraphs'])==3
            split=take('text.segment_chunks',{'text':notes,'max_chars':40});assert ''.join(x['text'] for x in split['chunks'])==notes
            assert ps['source_sha256']==split['source_sha256']==hashlib.sha256(notes.encode()).hexdigest()
            matches=take('text.rank_evidence',{'text':notes,'query':'soil moisture','limit':2})
            assert [x['text'] for x in matches['matches']]==[ps['paragraphs'][0]['text'],ps['paragraphs'][1]['text']]
            verified=take('text.verify_quotes',{'text':notes,'quotes':[{'id':str(i+1),'quote':v['text'],'start':v['start']} for i,v in enumerate(matches['matches'])]})
            assert all(q['status']=='EXACT_AT_OFFSET' for q in verified['quotes'])
            assert all(notes[q['start']:q['end']]==v['text'] for q,v in zip(verified['quotes'],matches['matches']))
            revision=notes.replace('4 points','5 points')
            diff=take('text.diff_lines',{'old':notes,'new':revision})
            assert diff['counts']['deleted']==1 and diff['counts']['inserted']==1
            assert ''.join(x for r in diff['changes'] for x in r['new_lines'])==revision
            rows=[['Evidence '+q['id'],notes[q['start']:q['end']],f"{q['start']}:{q['end']}"] for q in verified['quotes']]
            spec={'headers':['ID','Exact excerpt','Source offsets'],'alignments':['left','left','right'],'rows':rows}
            md=take('doc.markdown_table_render',spec)
            assert hashlib.sha256(md['markdown'].encode()).hexdigest()==md['sha256']
            parsed=take('doc.markdown_table_parse',{'markdown':md['markdown']});assert parsed==spec
            doc=take('pocket_native_docx_table',{'title':'Synthetic greenhouse evidence','headers':parsed['headers'],'rows':parsed['rows']})
            blob=base64.b64decode(doc['data_base64'],validate=True)
            assert len(blob)==doc['bytes'] and hashlib.sha256(blob).hexdigest()==doc['sha256']
            d=Document(io.BytesIO(blob));assert [[c.text for c in r.cells] for r in d.tables[0].rows]==[spec['headers'],*rows]
            with zipfile.ZipFile(io.BytesIO(blob)) as z:
                assert z.testzip() is None
                for f in z.namelist():
                    if f.endswith('.rels'):assert all(x.get('TargetMode')!='External' for x in ET.fromstring(z.read(f)))
            failure=ask('tools/call',{'name':'text.verify_quotes','arguments':{'text':notes,'quotes':[{'id':'a','quote':'','start':None}]}})
            assert 'error' in failure;refused+=1
            p.stdin.write('{"jsonrpc":"2.0","id":999,"method":"tools/call","params":{"name":"text.paragraph_spans","arguments":{"text":"a","text":"b"}}}\n');p.stdin.flush()
            assert json.loads(p.stdout.readline())['error']['code']==-32700;refused+=1
            assert ask('ping',{})['result']=={}
            print(json.dumps({'distinct_routes':len(used),'positive_calls':good,'direct_transport_refusals':len(bad),'unified_refusals':refused,'docx_readbacks':1,'source_sha256':ps['source_sha256'],'verified_rows':rows,'scope':'Synthetic source text to exact evidence offsets, literal Markdown round trip and independently read DOCX table.'},indent=2))
        finally:p.stdin.close();p.wait(timeout=20)
