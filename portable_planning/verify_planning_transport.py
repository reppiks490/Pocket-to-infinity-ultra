"""Real multi-tool static project-calendar task through one local MCP."""
import base64,hashlib,io,json,pathlib,subprocess,sys,tempfile
import xml.etree.ElementTree as ET
from openpyxl import load_workbook
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_planning'
CLI=[sys.executable,'-I','-B',str(HERE/'native_planning.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
with tempfile.TemporaryDirectory(prefix='pocket-project-schedule-') as tmp:
    bad=[b'{"tasks":[],"tasks":[]}',b'{"tasks":[],"\\u0074asks":[]}',b'{"tasks":"\xff"}',b'{"tasks":NaN}',b' '*400001,b'{"tasks":[],"__proto__":{}}']
    for a in bad:
        r=subprocess.run(CLI+['call','project.critical_path'],input=a,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=tmp,timeout=10)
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
            assert ask('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'planning-task-qa','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
            listed=ask('tools/list',{})['result']['tools'];expected=[r for g in json.loads((ROOT/'portable_unified/manifest.json').read_text()).values() for r in g];assert listed==expected and len(listed)>=190
            tasks=[{'id':'Design','duration':2,'predecessors':[]},{'id':'Prototype','duration':3,'predecessors':['Design']},{'id':'Notes','duration':1,'predecessors':['Design']},{'id':'Review','duration':1,'predecessors':['Prototype','Notes']}]
            plan=take('project.critical_path',{'tasks':tasks})
            assert plan['project_duration']==6 and plan['critical_path']==['Design','Prototype','Review']
            rules={'weekend':[5,6],'holidays':['2026-01-02']}
            day=take('calendar.business_days',{'start':'2026-01-01','end':'2026-01-09',**rules})
            assert day['dates']==['2026-01-01','2026-01-05','2026-01-06','2026-01-07','2026-01-08','2026-01-09']
            finish=take('calendar.business_offset',{'start':'2026-01-01','offset':plan['project_duration'],**rules})
            assert finish['date']=='2026-01-12'
            meetings=take('calendar.recurrence_preview',{'start':'2026-01-01','through':'2026-01-09','frequency':'weekly','interval':1,'max_occurrences':10})
            assert meetings['dates']==['2026-01-01','2026-01-08']
            converted=take('calendar.timezone_convert',{'local':meetings['dates'][1]+'T09:00:00','source_zone':'America/Chicago','target_zone':'Europe/London'})
            assert converted['target']=='2026-01-08T15:00:00+00:00'
            free=take('calendar.free_windows',{'bounds':[540,720],'busy':[[540,570],[600,630]],'minimum_minutes':30})
            assert free['qualifying_free']==[[570,600],[630,720]]
            rows=[['Task','Start date','Finish date inclusive','Days','Float','Critical']]
            for r in plan['tasks']:
                rows.append([r['id'],day['dates'][r['earliest_start']],day['dates'][r['earliest_finish']-1],r['duration'],r['total_float'],r['critical']])
            assert rows==[['Task','Start date','Finish date inclusive','Days','Float','Critical'],['Design','2026-01-01','2026-01-05',2,0,True],['Notes','2026-01-06','2026-01-06',1,2,False],['Prototype','2026-01-06','2026-01-08',3,0,True],['Review','2026-01-09','2026-01-09',1,0,True]]
            summary=[['Metric','Value'],['Project workdays',6],['Exclusive finish',finish['date']],['Second review London',converted['target']],['Free minutes',free['free_minutes']]]
            book=take('pocket_native_workbook',{'sheets':[{'name':'Plan','rows':rows},{'name':'Summary','rows':summary}]})
            blob=base64.b64decode(book['data_base64'],validate=True);assert hashlib.sha256(blob).hexdigest()==book['sha256'] and len(blob)==book['bytes']
            w=load_workbook(io.BytesIO(blob));assert w.sheetnames==['Plan','Summary']
            assert [list(row) for row in w['Plan'].values]==rows and [list(row) for row in w['Summary'].values]==summary;w.close()
            chart=take('pocket_native_schedule',{'days':plan['project_duration'],'tasks':[{'label':r['id'],'start':r['earliest_start']+1,'duration':r['duration']} for r in plan['tasks']]})
            svg=ET.fromstring(chart['svg']);texts=[''.join(e.itertext()) for e in svg.iter() if e.tag.endswith('}text')]
            assert all(r['id'] in texts for r in plan['tasks'])
            r=ask('tools/call',{'name':'project.critical_path','arguments':{'tasks':[{'id':'A','duration':1,'predecessors':['B']}]}});assert 'error' in r;refused+=1
            p.stdin.write('{"jsonrpc":"2.0","id":999,"method":"tools/call","params":{"name":"project.critical_path","arguments":{"tasks":[],"tasks":[]}}}\n');p.stdin.flush();assert json.loads(p.stdout.readline())['error']['code']==-32700;refused+=1
            assert ask('ping',{})['result']=={}
            print(json.dumps({'distinct_routes':len(used),'positive_calls':good,'direct_transport_refusals':len(bad),'unified_refusals':refused,'workbook_readbacks':1,'schedule_svg_readbacks':1,'verified_rows':rows,'summary':summary,'scope':'Synthetic dependency plan to business calendar, meeting-time conversion and free windows; actual editable workbook and SVG schedule.'},indent=2))
        finally:p.stdin.close();p.wait(timeout=20)
