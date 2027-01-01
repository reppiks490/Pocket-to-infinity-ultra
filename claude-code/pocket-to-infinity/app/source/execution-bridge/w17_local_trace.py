"""Verifies caller-sanitized event envelopes; never contacts servers or issues commands."""
import re
from collections import Counter
from w14_data_audit import integer,fields
ID=re.compile(r'[A-Za-z0-9_-]{1,40}')
METHODS={'initialize','notifications/initialized','tools/list','tools/call','ping'}
def ident(v):
 if type(v) is str and ID.fullmatch(v):return ('s',v)
 if type(v) in (int,float) and 0<=v<=1000000000 and v==int(v):return ('n',int(v))
 raise ValueError('sanitized id')
def name(v):
 if not isinstance(v,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_.-]{0,79}',v):raise ValueError('tool name')
 return v
def boolean(v):
 if type(v)is not bool:raise ValueError('boolean')
 return v
def trace(a):
 fields(a,['messages','complete_window']);complete=boolean(a['complete_window']);msgs=a['messages']
 if not isinstance(msgs,list) or not 1<=len(msgs)<=300:raise ValueError('messages')
 pending={};known=set();listed=False;initialized=False;notice=False
 counts=Counter();allowed={'jsonrpc','id','method','params','result','error'}
 for m in msgs:
  if type(m)is not dict or set(m)-allowed or m.get('jsonrpc')!='2.0':raise ValueError('envelope')
  if 'method' in m:
   method=m['method'];p=m.get('params',{})
   if method not in METHODS or type(p)is not dict or 'result'in m or 'error'in m:raise ValueError('request')
   if method=='notifications/initialized':
    if 'id'in m or p:raise ValueError('notice')
    if not initialized:counts['ordering_errors']+=1
    else:notice=True
    continue
   if 'id' not in m:raise ValueError('request id')
   key=ident(m['id'])
   if method=='tools/call':fields(p,['name']);tool=name(p['name']);counts['tool_calls']+=1
   else:
    if p:raise ValueError('sanitized params only')
    tool=None
   if method in ('tools/list','tools/call') and not initialized:counts['ordering_errors']+=1
   if method=='tools/call' and listed and tool not in known:counts['unknown_tool_calls']+=1
   if key in pending:counts['duplicate_requests']+=1
   else:pending[key]=method
  else:
   if 'id' not in m or 'params'in m or ('result'in m)==('error'in m):raise ValueError('response')
   key=ident(m['id']);method=pending.pop(key,None)
   if method is None:counts['unmatched_responses']+=1
   if 'error'in m:fields(m['error'],['code']);integer(m['error']['code'],-100000,100000);counts['error_responses']+=1;continue
   r=m['result']
   if type(r)is not dict:raise ValueError('sanitized result')
   if method=='initialize':
    fields(r,['protocolVersion'])
    if not isinstance(r['protocolVersion'],str) or not re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}',r['protocolVersion']):raise ValueError('version')
    initialized=True;counts['initialize_responses']+=1
   elif method=='tools/list':
    fields(r,['tools'])
    if not isinstance(r['tools'],list) or len(r['tools'])>100:raise ValueError('tools')
    for t in r['tools']:fields(t,['name'])
    known={name(t['name']) for t in r['tools']};listed=True;counts['tools_list_responses']+=1
   elif method=='tools/call':fields(r,['isError']);counts['tool_errors']+=int(boolean(r['isError']))
   elif r:raise ValueError('unmatched metadata response')
 return {'messages':len(msgs),'initialized':initialized,'initialized_notice_seen':notice,'known_tool_count':len(known),'pending_count':len(pending),'complete_window_declared':complete,'counts':{k:counts[k] for k in ('ordering_errors','unknown_tool_calls','duplicate_requests','unmatched_responses','error_responses','initialize_responses','tools_list_responses','tool_calls','tool_errors')},'needs_review':bool(counts['ordering_errors'] or counts['unknown_tool_calls'] or counts['duplicate_requests'] or counts['unmatched_responses'] or counts['error_responses'] or counts['tool_errors'] or complete and pending or initialized and not notice),'scope':'SANITIZED_USER_SUPPLIED_METADATA_ONLY_NO_SERVER_CONTACT'}
KINDS={'model_request_started','request_queued','response_recorded','request_applied','request_consumed','request_superseded','interrupted','cleanup','progress','audit'}
def events(a):
 fields(a,['events','complete_window']);complete=boolean(a['complete_window']);events=a['events']
 if not isinstance(events,list) or not 1<=len(events)<=300:raise ValueError('events')
 seqs=[];counts=Counter();state={};model=0;uncertain=0;cleanup=0;failures=0
 for e in events:
  fields(e,['seq','kind','data']);seqs.append(integer(e['seq'],1,1000000000));kind=e['kind'];d=e['data']
  if kind not in KINDS or type(d)is not dict:raise ValueError('kind')
  counts[kind]+=1
  if kind=='model_request_started':fields(d,['model_requests']);model+=integer(d['model_requests'],0,1000)
  elif kind in ('request_queued','response_recorded','request_applied','request_consumed','request_superseded'):
   fields(d,['request_id']);key=ident(d['request_id']);s=state.setdefault(key,{'queued':0,'response':False,'terminal':False})
   if kind=='request_queued':s['queued']+=1
   elif kind=='response_recorded':s['response']=True
   else:s['terminal']=True
  elif kind=='interrupted':fields(d,['unfinished_outcomes_unknown']);uncertain+=int(boolean(d['unfinished_outcomes_unknown']))
  elif kind=='cleanup':fields(d,['error']);cleanup+=int(boolean(d['error']))
  elif kind=='audit':
   fields(d,['status']);v=d['status']
   if v not in ('ok','error','failed','refused'):raise ValueError('status')
   failures+=int(v!='ok')
  elif kind=='progress':
   fields(d,['status'])
   if d['status'] not in ('pending','running','complete','failed','cancelled','unknown'):raise ValueError('status')
 unresolved=sum(s['queued']>0 and not(s['response'] or s['terminal']) for s in state.values())
 ordered=all(x<y for x,y in zip(seqs,seqs[1:]))
 return {'events':len(events),'kind_counts':dict(sorted(counts.items())),'sequence_order_ok':ordered,'duplicate_sequence_count':len(seqs)-len(set(seqs)),'model_requests':model,'request_count':len(state),'unresolved_count':unresolved if complete else None,'complete_window_declared':complete,'interrupted_unknown_count':uncertain,'cleanup_error_count':cleanup,'tool_failure_count':failures,'needs_review':bool(not ordered or complete and unresolved or uncertain or cleanup or failures),'scope':'SANITIZED_USER_SUPPLIED_EVENT_METADATA_ONLY_NO_TARGET_OR_RETRY'}
