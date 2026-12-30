import tempfile,pathlib,sys,zipfile,hashlib,json,subprocess
with tempfile.TemporaryDirectory() as d:
 p=pathlib.Path(d)/'Pocket Ω';p.mkdir()
 with zipfile.ZipFile('build-galaxy/pocket.zip') as z:assert z.testzip() is None;z.extractall(p)
 members=(p/'SHA256SUMS.txt').read_text().splitlines()
 for line in members:
  h,n=line.split('  ',1);assert hashlib.sha256((p/n).read_bytes()).hexdigest()==h
 proc=subprocess.Popen([sys.executable,'-I','-B',str(p/'MCPLaunch.py')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
 def call(method,params):
  proc.stdin.write(json.dumps(dict(jsonrpc='2.0',id=1,method=method,params=params))+'\n');proc.stdin.flush();return json.loads(proc.stdout.readline())['result']
 assert call('initialize',{'protocolVersion':'2025-11-25'})['protocolVersion']=='2025-11-25'
 names=['stats.conformal_class_calibrate','stats.conformal_classwise_calibrate','stats.conformal_class_sets','stats.conformal_class_evaluate'];cases=json.load(open('p12m-references.json'))['valid'];rows=[]
 for n in names:
  c=next(x for x in cases if x['route']==n);r=call('tools/call',{'name':'pocket_execute','arguments':{'route':n,'arguments':c['args'],'mode':'execute'}});x=json.loads(r['content'][0]['text']);assert x['status']=='EXECUTED' and x['result']==c['python_result'],x;rows.append({'route':n,'result_sha256':x['result_sha256']})
 wf=json.load(open('p12m-references.json'))['workflow'];r=call('tools/call',{'name':'pocket_execute','arguments':{'steps':wf['steps'],'mode':'execute'}});chain=json.loads(r['content'][0]['text']);assert chain['status']=='WORKFLOW_EXECUTED' and len(chain['steps'])==4
 for x,y in zip(chain['steps'],wf['python_result']['steps']):assert x['id']==y['id'] and x['receipt']['result']==y['receipt']['result'] and x['receipt']['status']=='EXECUTED'
 by_id={x['id']:x['receipt']['result'] for x in chain['steps']}
 rows.append({'workflow':'Synthetic conformal set audit','actual_steps':4,'marginal_rank':by_id['marginal']['rank'],'classwise_thresholds':by_id['classwise']['thresholds'],'coverage':by_id['evaluate']['coverage'],'mean_size':by_id['evaluate']['mean_size'],'empty_sets':by_id['evaluate']['empty_sets']})
 proc.stdin.close();assert proc.wait(timeout=5)==0
 print(json.dumps({'verified_members':len(members),'actual_stdio':rows},indent=2))
