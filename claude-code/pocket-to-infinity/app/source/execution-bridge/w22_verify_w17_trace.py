import json,pathlib
from pocket_executor import Executor
e=Executor();assert len(e.routes)==805,len(e.routes)
cases=[]
def ck(route,a,want=None,status='EXECUTED'):
 r=e.run(route,a,'execute');assert r['status']==status,r
 if want is not None:
  for k,v in want.items():assert r['result'][k]==v,(k,r)
 if status=='REFUSED':assert not r['attempted']
 cases.append({'route':route,'arguments':a,'status':status,'result':r.get('result')})
M='mcp.protocol_trace_audit';N='noca.task_event_audit'
def req(i,m,p=None):return {'jsonrpc':'2.0','id':i,'method':m,**({'params':p} if p is not None else {})}
def res(i,p):return {'jsonrpc':'2.0','id':i,'result':p}
good=[req(1,'initialize'),res(1,{'protocolVersion':'2025-11-25'}),{'jsonrpc':'2.0','method':'notifications/initialized'},req(2,'tools/list'),res(2,{'tools':[{'name':'demo'}]}),req(3,'tools/call',{'name':'demo'}),res(3,{'isError':False})]
ck(M,{'messages':good,'complete_window':True},{'initialized':True,'known_tool_count':1,'pending_count':0,'needs_review':False})
ck(M,{'messages':good+[req('x','tools/call',{'name':'unlisted'}),req('x','ping'),res('y',{})],'complete_window':True},{'pending_count':1,'needs_review':True,'counts':{'ordering_errors':0,'unknown_tool_calls':1,'duplicate_requests':1,'unmatched_responses':1,'error_responses':0,'initialize_responses':1,'tools_list_responses':1,'tool_calls':2,'tool_errors':0}})
ck(M,{'messages':[req(1,'tools/list'),res(1,{'tools':[]})],'complete_window':True},{'initialized':False,'needs_review':True})
ck(M,{'messages':good+[req(4,'tools/call',{'name':'demo'}),res(4,{'isError':True})],'complete_window':True},{'needs_review':True})
ck(M,{'messages':[req(1,'ping')],'complete_window':False},{'pending_count':1,'needs_review':False})
for a in [{'messages':[req(1,'tools/call',{'name':'demo','arguments':{}})],'complete_window':True},{'messages':[req(1,'unknown')],'complete_window':True},{'messages':[req({},'ping')],'complete_window':True},{'messages':[req(1,'ping')],'complete_window':0},{'messages':[{'jsonrpc':'2.0','id':1,'error':{'code':1,'message':'payload'}}],'complete_window':True},{'messages':[],'complete_window':True}]:ck(M,a,status='REFUSED')
def ev(seq,kind,data):return {'seq':seq,'kind':kind,'data':data}
goodn=[ev(1,'model_request_started',{'model_requests':2}),ev(2,'request_queued',{'request_id':'x'}),ev(3,'response_recorded',{'request_id':'x'}),ev(4,'request_consumed',{'request_id':'x'})]
ck(N,{'events':goodn,'complete_window':True},{'model_requests':2,'unresolved_count':0,'needs_review':False})
ck(N,{'events':goodn+[ev(4,'request_queued',{'request_id':'y'}),ev(6,'interrupted',{'unfinished_outcomes_unknown':True}),ev(7,'cleanup',{'error':True}),ev(8,'audit',{'status':'refused'})],'complete_window':True},{'sequence_order_ok':False,'duplicate_sequence_count':1,'unresolved_count':1,'interrupted_unknown_count':1,'cleanup_error_count':1,'tool_failure_count':1,'needs_review':True})
ck(N,{'events':[ev(1,'request_queued',{'request_id':'x'})],'complete_window':False},{'unresolved_count':None,'needs_review':False})
ck(N,{'events':[ev(1,'request_queued',{'request_id':'x'}),ev(2,'request_superseded',{'request_id':'x'})],'complete_window':True},{'unresolved_count':0,'needs_review':False})
for a in [{'events':[ev(1,'model_request_started',{'model_requests':1001})],'complete_window':True},{'events':[ev(1,'request_queued',{'request_id':'x','target':'x'})],'complete_window':True},{'events':[ev(1,'unknown',{})],'complete_window':True},{'events':[ev(0,'cleanup',{'error':False})],'complete_window':True},{'events':[ev(1,'audit',{'status':'bad'})],'complete_window':True},{'events':[],'complete_window':False}]:ck(N,a,status='REFUSED')
pathlib.Path('COMPUTE_W17_PY.json').write_text(json.dumps(cases,indent=2));print(len(cases),'actual Python calls;',sum(c['status']=='EXECUTED' for c in cases),'executed')
