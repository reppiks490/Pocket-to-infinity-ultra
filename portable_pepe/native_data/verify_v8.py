"""Actual local CLI and stdio verification of nine newly registered fixed methods."""
import hashlib,json,pathlib,subprocess,sys,copy
BASE=[sys.executable,'-I','-B',str(pathlib.Path(__file__).with_name('native_data.py'))]
def call(name,args,mode,refused=False):
 if mode=='cli':
  r=subprocess.run(BASE+['call',name],input=json.dumps(args),text=True,capture_output=True,timeout=10)
  if refused:assert r.returncode!=0 and not r.stdout;return
  assert r.returncode==0,r.stderr
  return json.loads(r.stdout)
 q=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25'}},{'jsonrpc':'2.0','id':2,'method':'tools/call','params':{'name':name,'arguments':args}}]
 r=subprocess.run(BASE+['mcp'],input=''.join(json.dumps(x)+'\n' for x in q),text=True,capture_output=True,timeout=10,check=True)
 i,z=map(json.loads,r.stdout.splitlines());assert i['result']['serverInfo']['version']=='66.0.0'
 if refused:assert z['error']['code']==-32602;return
 return json.loads(z['result']['content'][0]['text'])
def enc(*p):return [[str(x),'1'] for x in p]
poly={'left':enc(-2,1,1),'right':enc(-3,2,1)}
plan={'start':'2026-12-31','end':'2027-01-08','workweek':[1,2,3,4,5],'holidays':['2027-01-01'],'tasks':[{'id':'A','days':2,'predecessors':[]},{'id':'B','days':3,'predecessors':['A']}]}
paste={'rows':[[0,False,-0.0,None]],'anchor':'B1','expected':[[False,-0.0]],'replacement':[[0,0.0]]}
edit={'clips':[{'id':'C1','start_ms':4,'end_ms':9},{'id':'C2','start_ms':0,'end_ms':4}],'cues':[{'id':'A','start_ms':1,'end_ms':6,'text':'Original 😀'}]}
rename={'rows':[{'A':False,'B':0.0},{'A':None},{'B':-0.0}], 'mapping':[['A','B'],['B','A']]}
claims={'claims':[{'identity':'sample','event':'print','source':'A','date':'2024'},{'identity':'sample','event':'print','source':'B','date':'2024-02'},{'identity':'sample','event':'online','source':'A','date':'2023'}]}
gauge={'samples':[{'second':t,'epoch':e,'cumulative_micrometres':v} for t,e,v in [(0,'A',0),(1,'A',7),(2,'A',7),(3,'B',2),(4,'B',None),(5,'B',5),(6,'B',11)]],'max_gap_seconds':1}
prior='A😀B';anchors={'previous':prior,'current':'😀Q😀','previous_sha256':hashlib.sha256(prior.encode()).hexdigest(),'anchors':[{'id':'A','start':1,'end':2,'quote':'😀'}]}
positive=negative=0;reference=None
for mode in ('cli','stdio'):
 observed={}
 def use(name,args,check,bad):
  global positive,negative
  result=call(name,args,mode);assert check(result),name;observed[name]=result;positive+=1
  call(name,bad,mode,True);negative+=1
  return result
 use('math.rational_polynomial_gcd',poly,lambda x:x['gcd']==enc(-1,1) and x['left_quotient']==enc(2,1) and x['right_quotient']==enc(3,1),{'left':enc(0),'right':enc(0)})
 use('project.business_day_plan',plan,lambda x:x['project_last_workday']=='2027-01-07' and x['project_workdays']==5 and 'A,2,' in x['csv'],dict(plan,end='2026-12-31'))
 p=use('data.literal_paste_preview',paste,lambda x:len(x['changes'])==2 and json.dumps(x['rows'])=='[[0, 0, 0.0, null]]',dict(paste,expected=[[False,0.0]]))
 assert json.dumps(call('data.literal_paste_preview',{'rows':p['rows'],**p['inverse']},mode)['rows'])==json.dumps(paste['rows']);positive+=1
 use('media.silent_edit_cues',edit,lambda x:x['captioned_ms']==5 and x['duration_ms']==9 and x['uncovered_ms']==4 and x['cues'][0]['source_start_ms']==4,dict(edit,clips=edit['clips']*2))
 r=use('data.rename_fields_exact',rename,lambda x:json.dumps(x['rows'])==json.dumps([{'B':False,'A':0.0},{'B':None},{'A':-0.0}]),dict(rename,mapping=[['A','B']]))
 assert json.dumps(call('data.rename_fields_exact',{'rows':r['rows'],'mapping':r['inverse']},mode)['rows'])==json.dumps(rename['rows']);positive+=1
 use('research.publication_date_claim_compare',claims,lambda x:x['groups'][1]['possible_intersection']==['2024-02-01','2024-02-29'] and x['groups'][1]['verified_publication_date'] is None,{'claims':claims['claims']*2})
 use('science.gauge_increment_ledger',gauge,lambda x:x['observed_micrometres']==13 and x['observed_seconds']==3 and x['complete_within_supplied_window'] is False,dict(gauge,max_gap_seconds=0))
 use('text.revision_anchors',anchors,lambda x:x['anchors'][0]['status']=='ambiguous' and x['anchors'][0]['occurrence_count']==2,dict(anchors,previous_sha256='0'*64))
 receipt=call('doc.plain_pages',{'lines_per_page':3,'sections':[{'heading':'First','lines':['original <tag>','continuation','third']},{'heading':'Next','lines':['text']}]},mode);positive+=1
 use('doc.logical_pages_html',{'title':'Original','receipt':receipt},lambda x:x['page_count']==2 and x['line_count']==6 and '&lt;tag&gt;' in x['html'] and hashlib.sha256(x['html'].encode()).hexdigest()==x['html_sha256'],{'title':'Original','receipt':dict(receipt,text='wrong')})
 if reference is not None:assert json.dumps(observed,sort_keys=True)==json.dumps(reference,sort_keys=True)
 reference=observed
print(json.dumps({'fixed_methods':132,'new_methods':9,'positive_transport_calls':positive,'refusals':negative}))
