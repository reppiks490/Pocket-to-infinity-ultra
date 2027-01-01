"""Actual local stdio workflow replay, no external dispatch."""
import subprocess,sys,json
steps=[{'id':'base','route':'math.summary','arguments':{'values':[1,2,3]}},{'id':'metric','route':'text.metrics','arguments':{'text':'one two three'}},{'id':'q','route':'math.quantile','arguments':{'values':[{'$ref':'base','path':'/mean'},{'$ref':'metric','path':'/words'}],'q':.5}},{'id':'digest','route':'math.sha256','arguments':{'text':'done'},'when':{'$ref':'q','path':'/quantile','equals':2.5}}]
with subprocess.Popen([sys.executable,'mcp_stdio.py'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
 def send(i,mode,controls=None,spec=None):
  a={'steps':steps if spec is None else spec,'mode':mode}
  if controls:a['controls']=controls
  p.stdin.write(json.dumps({'jsonrpc':'2.0','id':i,'method':'tools/call','params':{'name':'pocket_execute','arguments':a}})+'\n');p.stdin.flush()
  return json.loads(json.loads(p.stdout.readline())['result']['content'][0]['text'])
 plan=send(1,'plan');run=send(2,'execute');pause=send(3,'execute',{'max_new_steps':2});resume=send(4,'execute',{'checkpoint':pause['checkpoint']})
 assert plan['status']=='WORKFLOW_PLANNED' and run['status']==resume['status']=='WORKFLOW_EXECUTED'
 assert pause['status']=='WORKFLOW_PAUSED' and resume['steps'][2]['receipt']['result_sha256']==run['steps'][2]['receipt']['result_sha256']
 series=[{'id':'returns','route':'math.returns','arguments':{'values':[1,2,4],'kind':'simple'}},{'id':'stats','route':'math.summary','arguments':{'values':{'$ref':'returns','path':'/returns'}}}]
 actualSeries=send(5,'execute',spec=series);assert actualSeries['status']=='WORKFLOW_EXECUTED' and actualSeries['steps'][1]['receipt']['result']['mean']==1
 skipped=[{'id':'a','route':'math.summary','arguments':{'values':[1,3]}},{'id':'b','route':'math.summary','arguments':{'values':[4,6]},'when':{'$ref':'a','path':'/mean','equals':99}},{'id':'c','route':'math.summary','arguments':{'values':[{'$ref':'b','path':'/mean'}]}}]
 pausedSkip=send(6,'execute',{'max_new_steps':1},skipped);resumedSkip=send(7,'execute',{'checkpoint':pausedSkip['checkpoint']},skipped);cancelled=send(8,'execute',{'cancel':True},skipped)
 assert [x['receipt']['status'] for x in resumedSkip['steps']]==['EXECUTED','BRANCH_SKIPPED','DEPENDENCY_SKIPPED'] and cancelled['status']=='WORKFLOW_CANCELLED'
 with open('../p15c-portable-proof.json','w') as f:json.dump(dict(plan=plan,run=run,paused=pause,resumed=resume,actualSeries=actualSeries,pausedSkip=pausedSkip,resumedSkip=resumedSkip,cancelled=cancelled),f,indent=2)
 p.stdin.close();p.wait(timeout=5)
 print('Portable actual stdio plan, execute, pause and resume PASS')
