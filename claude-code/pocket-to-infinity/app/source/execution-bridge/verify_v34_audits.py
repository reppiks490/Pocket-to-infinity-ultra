import json,pathlib
from pocket_executor import Executor
e=Executor();assert len(e.routes)==800
a=json.loads(pathlib.Path('galaxy/examples.json').read_text());cases=[]
S='skill.bundle_audit';M='mcp.toolset_manifest'
def check(r,x,status='EXECUTED',test=None):
 z=e.run(r,x,'execute');assert z['status']==status,(r,z)
 if status=='REFUSED':assert z['attempted']==False
 if test:test(z['result'])
 cases.append({'route':r,'arguments':x,'status':status,'result':z.get('result')})
check(S,a[S],test=lambda v:(_ for _ in ()).throw(AssertionError(v)) if not(v['valid'] and v['declared_invocation_points_present'] and not v['invocation_ready']) else None)
check(M,a[M],test=lambda v:(_ for _ in ()).throw(AssertionError(v)) if v['manifest']['tools'][0]['execution_verified'] else None)
check(S,{'skill_markdown':'---\nname: test\ndescription: local demo\n---\nRead [missing](notes.md).','files':[]})
check(S,{'skill_markdown':'---\nname: demo\ndescription: local\n---','files':[{'path':'../outside','content':'sample'}]},'REFUSED')
check(S,{'skill_markdown':'---\nname: demo\ndescription: local\n---','files':[{'path':'C:/outside','content':'sample'}]},'REFUSED')
check(S,{'skill_markdown':'a','files':[{'path':'notes.md','content':'a'},{'path':'NOTES.MD','content':'b'}]},'REFUSED')
check(S,{'skill_markdown':'---\nname: demo\ndescription: local\n---\n','files':[{'path':'example.txt','content':'-----BEGIN PRIVATE KEY-----\nFIXTURE ONLY'}]})
check(M,{'server_name':'sample-server','transport':'stdio','tools':[{'name':'demo','description':'Only metadata','inputSchema':{'type':'object','properties':{}}},{'name':'demo','inputSchema':{'type':'object','properties':{}}}]})
check(M,{'server_name':'sample-server','transport':'stdio','tools':[{'name':'observe','inputSchema':{'type':'object','properties':{}},'annotations':{'readOnlyHint':True}},{'name':'change','inputSchema':{'type':'object'},'annotations':{'destructiveHint':True}}],'bindings':[{'tool_name':'unseen','route':'sample.metadata'}]})
check(M,{'server_name':'sample-server','transport':'streamable_http','endpoint':'https://example.com/mcp','tools':[]},'REFUSED')
check(M,{'server_name':'sample-server','transport':'stdio','endpoint':None,'tools':[]},'REFUSED')
check(M,{'server_name':'sample-server','transport':'stdio','tools':[],'bindings':[{'tool_name':'demo','route':'sample.metadata'},{'tool_name':'demo','route':'sample.other'}]},'REFUSED')
pathlib.Path('V34_AUDITS_PY.json').write_text(json.dumps(cases,indent=2));print(len(cases),sum(x['status']=='EXECUTED' for x in cases),'executed')
