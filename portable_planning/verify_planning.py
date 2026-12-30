"""Known-output independent cases for six static planning operations."""
import json,pathlib,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_planning'
CLI=[sys.executable,'-I','-B',str(HERE/'native_planning.py')]
GATE=[sys.executable,'-I','-B',str(ROOT/'portable_unified/unified.py')]
manifest=json.loads((HERE/'manifest.json').read_text())
names={x['name'] for x in manifest}
def verify(unified=False):
    with tempfile.TemporaryDirectory(prefix='planning-qa-') as tmp:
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
        try:
            if unified:
                assert rpc('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'planning-fixtures','version':'1'}})['result']['serverInfo']['name']=='pocket-ultra-unified'
                listed=rpc('tools/list',{})['result']['tools']
            else:listed=json.loads(subprocess.check_output(CLI+['list'],text=True,cwd=tmp))
            assert [x for x in listed if x['name'] in names]==manifest
            z={'local':'2026-11-01T01:30:00','source_zone':'America/Chicago','target_zone':'Asia/Tokyo'}
            x=take('calendar.timezone_convert',{**z,'fold':0});y=take('calendar.timezone_convert',{**z,'fold':1})
            assert (x['source'],x['utc'],x['target'],x['ambiguous_source'])==('2026-11-01T01:30:00-05:00','2026-11-01T06:30:00+00:00','2026-11-01T15:30:00+09:00',True)
            assert (y['source'],y['utc'],y['target'],y['ambiguous_source'])==('2026-11-01T01:30:00-06:00','2026-11-01T07:30:00+00:00','2026-11-01T16:30:00+09:00',True)
            r=take('calendar.timezone_convert',{'local':'2026-11-01T07:30:00','source_zone':'UTC','target_zone':'America/Chicago'});assert r['target_fold']==1 and r['target']==y['source']
            r=take('calendar.timezone_convert',{'local':'2026-01-01T00:00:00','source_zone':'Asia/Kolkata','target_zone':'UTC'});assert r['utc']=='2025-12-31T18:30:00+00:00' and not r['ambiguous_source']
            rules={'weekend':[5,6],'holidays':['2026-01-02','2026-01-03']}
            r=take('calendar.business_days',{'start':'2026-01-01','end':'2026-01-05',**rules});assert r['dates']==['2026-01-01','2026-01-05'] and (r['inclusive_calendar_days'],r['weekend_days'],r['holiday_nonweekend_days'],r['business_days'])==(5,2,1,2)
            r=take('calendar.business_days',{'start':'2024-02-28','end':'2024-03-01','weekend':[],'holidays':[]});assert r['dates']==['2024-02-28','2024-02-29','2024-03-01']
            r=take('calendar.business_days',{'start':'2026-01-03','end':'2026-01-03',**rules});assert r['business_days']==0 and r['holiday_nonweekend_days']==0
            r=take('calendar.business_offset',{'start':'2026-01-01','offset':1,**rules});assert r['date']=='2026-01-05' and r['calendar_days_traversed']==4
            r=take('calendar.business_offset',{'start':'2026-01-05','offset':-1,**rules});assert r['date']=='2026-01-01' and r['calendar_days_traversed']==4
            r=take('calendar.business_offset',{'start':'2026-01-03','offset':0,**rules});assert r['date']=='2026-01-03' and not r['result_is_business_day']
            r=take('calendar.recurrence_preview',{'start':'2024-01-31','through':'2024-05-31','frequency':'monthly','interval':1,'max_occurrences':10});assert r['dates']==['2024-01-31','2024-03-31','2024-05-31'] and r['skipped_missing_month_day']==2 and not r['truncated']
            r=take('calendar.recurrence_preview',{'start':'2026-01-01','through':'2026-01-20','frequency':'weekly','interval':1,'max_occurrences':2});assert r['dates']==['2026-01-01','2026-01-08'] and r['truncated']
            r=take('calendar.recurrence_preview',{'start':'2024-02-28','through':'2024-03-01','frequency':'daily','interval':1,'max_occurrences':3});assert r['dates']==['2024-02-28','2024-02-29','2024-03-01'] and not r['truncated']
            r=take('calendar.free_windows',{'bounds':[480,600],'busy':[[450,490],[510,530],[525,540],[540,550],[590,610]],'minimum_minutes':15})
            assert r['merged_busy']==[[480,490],[510,550],[590,600]] and r['all_free']==[[490,510],[550,590]] and r['qualifying_free']==r['all_free'] and r['free_minutes']==60 and r['busy_minutes']==60
            r=take('calendar.free_windows',{'bounds':[0,60],'busy':[[0,60]],'minimum_minutes':10});assert r['all_free']==[] and r['free_minutes']==0
            r=take('calendar.free_windows',{'bounds':[0,60],'busy':[[10,40]],'minimum_minutes':15});assert r['qualifying_free']==[[40,60]] and r['all_free']==[[0,10],[40,60]]
            tasks=[{'id':'D','duration':1,'predecessors':['B','C']},{'id':'B','duration':3,'predecessors':['A']},{'id':'A','duration':2,'predecessors':[]},{'id':'C','duration':1,'predecessors':['A']},{'id':'E','duration':2,'predecessors':[]}]
            r=take('project.critical_path',{'tasks':tasks})
            assert r['project_duration']==6 and r['critical_path']==['A','B','D'] and r['critical_tasks']==['A','B','D']
            assert {v['id']:(v['earliest_start'],v['earliest_finish'],v['latest_start'],v['latest_finish'],v['total_float']) for v in r['tasks']}=={'A':(0,2,0,2,0),'B':(2,5,2,5,0),'C':(2,3,4,5,2),'D':(5,6,5,6,0),'E':(0,2,4,6,4)}
            r=take('project.critical_path',{'tasks':[{'id':'B','duration':2,'predecessors':[]},{'id':'A','duration':2,'predecessors':[]},{'id':'C','duration':1,'predecessors':['B','A']}]});assert r['critical_path']==['A','C'] and set(r['critical_tasks'])=={'A','B','C'}
            assert used==names
            for n in names:reject(n,{'extra':True})
            for n,a in [
              ('calendar.timezone_convert',z),('calendar.timezone_convert',{**z,'local':'2026-03-08T02:30:00','fold':0}),('calendar.timezone_convert',{**z,'local':'2026-03-08T02:30:00','fold':1}),('calendar.timezone_convert',{**z,'source_zone':'unsupported'}),('calendar.timezone_convert',{**z,'fold':True}),('calendar.timezone_convert',{**z,'local':'2026-01-01T00:00:00','fold':1}),('calendar.timezone_convert',{**z,'local':'2026-01-01T00:00:00Z'}),
              ('calendar.business_days',{'start':'2026-01-05','end':'2026-01-01',**rules}),('calendar.business_days',{'start':'2026-02-30','end':'2026-03-01',**rules}),('calendar.business_days',{'start':'2026-01-01','end':'2026-01-05',**rules,'weekend':[5,5]}),('calendar.business_days',{'start':'2026-01-01','end':'2026-01-05',**rules,'weekend':list(range(7))}),('calendar.business_days',{'start':'2026-01-01','end':'2026-01-05',**rules,'holidays':['2026-01-02']*2}),('calendar.business_offset',{'start':'1970-01-01','offset':-1,**rules}),('calendar.business_offset',{'start':'2026-01-01','offset':True,**rules}),
              ('calendar.recurrence_preview',{'start':'2026-01-01','through':'2026-01-05','frequency':'weekly','interval':0,'max_occurrences':2}),('calendar.recurrence_preview',{'start':'2026-01-01','through':'2026-01-05','frequency':'unbounded','interval':1,'max_occurrences':2}),('calendar.recurrence_preview',{'start':'2026-01-01','through':'2026-01-05','frequency':'daily','interval':1,'max_occurrences':0}),
              ('calendar.free_windows',{'bounds':[30,10],'busy':[],'minimum_minutes':1}),('calendar.free_windows',{'bounds':[0,60],'busy':[[30,30]],'minimum_minutes':1}),('calendar.free_windows',{'bounds':[0,60],'busy':[[0,1441]],'minimum_minutes':1}),
              ('project.critical_path',{'tasks':[]}),('project.critical_path',{'tasks':[{'id':'A','duration':1,'predecessors':['B']}]}),('project.critical_path',{'tasks':[{'id':'A','duration':1,'predecessors':['B']},{'id':'B','duration':1,'predecessors':['A']}]}),('project.critical_path',{'tasks':[{'id':'A','duration':1,'predecessors':[]},{'id':'A','duration':1,'predecessors':[]}]}),('project.critical_path',{'tasks':[{'id':'A','duration':0,'predecessors':[]}]}),('project.critical_path',{'tasks':[{'id':'A','duration':1,'predecessors':['A']}]}),('unknown',{})]:reject(n,a)
            if unified:assert rpc('ping',{})['result']=={}
        finally:
            if p:p.stdin.close();p.wait(timeout=20)
        return {'entrypoints':len(names),'positive_calls':good,'refusals':bad,'scope':'Bounded synthetic project/calendar calculations, explicit DST folds and gaps, exact workdays, recurrences, intervals and critical path'}
if __name__=='__main__':print(json.dumps(verify('--unified' in sys.argv),indent=2))
