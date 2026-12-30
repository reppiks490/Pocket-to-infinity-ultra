"""Actual offline task MCP and representative generated artifacts."""
import hashlib,json,pathlib,subprocess,sys,tempfile,zipfile
def req(i,method,params):return dict(id=i,jsonrpc='2.0',method=method,params=params)
def task(i,r,mode):return req(i,'tools/call',dict(name='pocket_task',arguments=dict(request=r,mode=mode)))
def body(reply):return json.loads(reply['result']['content'][0]['text'])
with tempfile.TemporaryDirectory() as d:
 root=pathlib.Path(d)
 with zipfile.ZipFile('build-galaxy/pocket.zip') as z:assert z.testzip() is None;z.extractall(root)
 for line in (root/'SHA256SUMS.txt').read_text().splitlines():
  h,n=line.split('  ',1);assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
 request={'goal':'Total sales by region','inputs':{'csv':'Region,Sales\nNorth,10\nSouth,4\nNorth,3','checks':[{'step':'aggregate','path':'/groups/0/sum','equals':13}]},'permissions':{'allow_local_compute':True,'allow_public_reads':False}}
 batch=[req(1,'initialize',{'protocolVersion':'2025-11-25'}),req(2,'tools/list',{}),task(3,request,'plan'),task(4,request,'execute'),task(5,{**request,'execute_authorized':True},'execute'),task(6,{'goal':'Build a task tracker','inputs':{'tasks':['Test review','Archive source']},'permissions':{'allow_local_compute':True,'allow_public_reads':False},'execute_authorized':True},'execute'),task(7,{'goal':'Gather literature studies','inputs':{'query':'solar energy'},'permissions':{'allow_public_reads':False},'execute_authorized':True},'execute')]
 p=subprocess.run([sys.executable,'-I','-B',str(root/'MCPLaunch.py')],input=('\n'.join(map(json.dumps,batch))+'\n').encode(),capture_output=True,timeout=35);assert p.returncode==0,p.stderr.decode()[-1000:]
 rr=[json.loads(x) for x in p.stdout.splitlines()];assert len(rr)==len(batch) and rr[0]['result']['protocolVersion']=='2025-11-25'
 tools={x['name'] for x in rr[1]['result']['tools']};assert {'pocket_task','pocket_execute','pocket_execution_routes'}<=tools
 plan,denied,actual,app,public=map(body,rr[2:])
 assert plan['status']=='TASK_PLANNED' and not plan['attempted'] and plan['receipts']==[]
 assert denied['status']=='TASK_BLOCKED' and not denied['attempted']
 assert actual['status']=='TASK_EXECUTED' and actual['checks'][0]['status']=='PASS'
 assert app['status']=='TASK_EXECUTED' and hashlib.sha256(app['artifact']['html'].encode()).hexdigest()==app['artifact']['html_sha256']
 assert public['status']=='TASK_BLOCKED' and not public['attempted']
 if '--save-artifacts' in sys.argv:
  out=pathlib.Path('../package/task-artifacts');out.mkdir(parents=True,exist_ok=True)
  (out/'sales-report.md').write_text(actual['artifact']['draft'],encoding='utf-8')
  (out/'task-tracker.html').write_text(app['artifact']['html'],encoding='utf-8')
  (out/'task-receipts.json').write_text(json.dumps({'sales':actual,'tracker':app},indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
 print(json.dumps({'actual_portable':True,'tools':sorted(tools),'task_plan_status':plan['status'],'unauthorized_status':denied['status'],'task_status':actual['status'],'checks':actual['checks'],'task_receipt_routes':[x['route'] for x in actual['receipts']],'artifact_state':actual['artifact']['state'],'app_status':app['status'],'app_html_sha256':app['artifact']['html_sha256'],'public_default_block':public['status'],'public_calls':False}))
