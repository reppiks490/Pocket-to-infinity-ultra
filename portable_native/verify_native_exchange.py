"""Fresh local subprocess verification; only static first-party synthetic examples."""
import base64, hashlib, io, json, pathlib, struct, subprocess, sys, tempfile, xml.etree.ElementTree as ET, zipfile
ROOT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from a_exchange import TOOLS


def contains(actual,expected):
    if isinstance(expected,dict):return isinstance(actual,dict) and all(k in actual and contains(actual[k],v) for k,v in expected.items())
    if isinstance(expected,list):return isinstance(actual,list) and len(actual)==len(expected) and all(contains(a,b) for a,b in zip(actual,expected))
    return actual==expected


def artifact(v):
    data=base64.b64decode(v['file']['base64'],validate=True)
    assert len(data)==v['bytes'] and hashlib.sha256(data).hexdigest()==v['sha256']
    return data

with tempfile.TemporaryDirectory(prefix='Pocket ULTRA Ω ') as work:
    p=subprocess.Popen([sys.executable,'-I','-B',str(ROOT/'native_exchange.py'),'mcp'],cwd=work,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf-8')
    seq=0; positive=0; refused=0
    def ask(m,a):
        global seq
        seq+=1;p.stdin.write(json.dumps(dict(jsonrpc='2.0',id=seq,method=m,params=a))+'\n');p.stdin.flush()
        r=json.loads(p.stdout.readline());assert r['id']==seq;return r
    def call(n,a):return ask('tools/call',dict(name=n,arguments=a))
    def good(n,a):
        global positive
        r=call(n,a);assert not r['result']['isError'],(n,r);positive+=1
        v=json.loads(r['result']['content'][0]['text'])
        if 'file' in v:artifact(v)
        return v
    def bad(n,a):
        global refused
        assert call(n,a)['result']['isError'],(n,a);refused+=1
    try:
        assert ask('initialize',dict(protocolVersion='2024-11-05',capabilities={},clientInfo={'name':'fresh-ultra','version':'1'}))['result']['serverInfo']['name']=='pocket-ultra-native-exchange'
        schemas=ask('tools/list',{})['result']['tools'];assert len(schemas)==68 and {x['name'] for x in schemas}==set(TOOLS)
        for n,o in TOOLS.items():
            assert contains(good(n,o.example),o.expected),(n,o.expected)
            bad(n,{} if o.schema['required'] else {next(iter(o.schema['properties'])):None})
            bad(n,dict(o.example,extra=True))
        bad('unregistered.route',{});bad('doc.odt_create',[])
        refs=[dict(title='Climate & water',year=2025,authors=['Wei, Lin','Kim'],journal='Report',doi='10.5555/example')]
        v=good('exchange.ris_create',dict(articles=refs));assert good('exchange.ris_read',dict(text=artifact(v).decode()))['records'][0]['AU']==refs[0]['authors']
        v=good('exchange.matrix_market',{'matrix':[[0,2],[3,0]]});text=artifact(v).decode();lines=[l for l in text.splitlines() if l and not l.startswith('%')];assert lines[0]=='2 2 2';rows=[tuple(map(float,l.split())) for l in lines[1:]];assert set(rows)=={(1.,2.,2.),(2.,1.,3.)};assert good('exchange.matrix_read',{'text':text})['matrix']==[[0,2],[3,0]]
        for n in ('tmx','xliff'):
            v=good('exchange.'+n,dict(source='en',target='fr',pairs=[['A < B','A & B']]));ET.fromstring(artifact(v))
        ET.fromstring(artifact(good('exchange.graphml',dict(edges=[['A & B','C < D',3]]))))
        v=good('exchange.jsonl_create',dict(rows=[{'name':'日本語','x':1},{'name':'Ω'}]));r=good('exchange.jsonl_read',dict(text=artifact(v).decode()));assert r['incompleteLines']==[2] and r['rows'][0]['name']=='日本語'
        bad('exchange.jsonl_read',dict(text='{"a":1,"a":2}'))
        bad('exchange.bibtex',dict(articles=[dict(refs[0],title='bad {tex}')]))
        v=good('doc.ics_events',{'events':[['Lab Ω','2026-06-14T13:00:00Z','2026-06-14T14:15:00Z','Room B']]});assert v['totalMinutes']==75 and b'DTSTART:20260614T130000Z' in artifact(v)
        v=good('doc.vcard_create',{'contacts':[['Kai','Lee','kai@example.org','+1 555 0102']]});r=good('doc.vcard_index',{'text':artifact(v).decode()});assert r['contacts']==r['emails']==1
        cues=[[100,900,'First'],[1100,2500,'Second']];v=good('caption.srt_create',{'cues':cues});assert good('caption.srt_read',{'text':artifact(v).decode()})['cues']==cues
        r=good('caption.retime',{'text':artifact(v).decode(),'offsetMs':50,'scale':2});assert r['firstStartMs']==250 and r['lastEndMs']==5050
        bad('caption.srt_create',{'cues':[[100,50,'Invalid']]})
        places=[['A & B',5,6],['C',8,9]];v=good('exchange.geojson',{'places':places});assert good('exchange.geojson_read',{'collection':json.loads(artifact(v))})['places']==places
        ET.fromstring(artifact(good('exchange.kml_route',{'places':places})));ET.fromstring(artifact(good('exchange.gpx_track',{'track':[[5,6,10],[8,9,20]]})))
        v=good('exchange.stl_mesh',{'vertices':[[0,0,0],[1,0,0],[0,1,0]],'triangles':[[0,1,2]]});blob=artifact(v);assert len(blob)==134 and struct.unpack_from('<I',blob,80)==(1,) and struct.unpack_from('<3f',blob,84)==(0.,0.,1.)
        bad('exchange.stl_mesh',{'vertices':[[0,0,0],[1,0,0],[2,0,0]],'triangles':[[0,1,2]]})
        for kind in ('odt','ods','pptx'):
            create='doc.'+kind+'_create';read='doc.'+kind+'_read';a=TOOLS[create].example;v=good(create,a);blob=artifact(v)
            with zipfile.ZipFile(io.BytesIO(blob)) as z:assert z.testzip() is None
            parsed=good(read,{'data':v['file']['base64']});assert parsed
            if kind=='odt':assert parsed['headings']==list(a['sections'])
            elif kind=='ods':assert parsed['rows']==a['rows']
            else:assert parsed['slide_count']==v['slides']
        print(json.dumps(dict(entrypoints=len(schemas),positive=positive,refusals=refused,scope='Fresh local MCP process, synthetic inputs, no external dispatch'),indent=2))
    finally:
        p.stdin.close();p.wait(timeout=20);p.stdout.close();p.stderr.close()
