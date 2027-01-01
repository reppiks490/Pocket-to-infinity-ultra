import json,pathlib
from pocket_executor import Executor
e=Executor();assert len(e.routes)==805
cases=[]
def ck(route,a,want=None,status='EXECUTED'):
 r=e.run(route,a,'execute');assert r['status']==status,r
 if want is not None:
  for k,v in want.items():assert r['result'][k]==v,(k,r)
 if status=='REFUSED':assert not r['attempted']
 cases.append({'route':route,'arguments':a,'status':status,'result':r.get('result')})
G='data.sequence_grid_audit';B='data.running_balance_audit'
ck(G,{'values':[0,5,15,15,13,-5,5],'origin':0,'step':5,'limit':3},{'issue_counts':{'duplicate':1,'backward':2,'off_grid':1,'gap':2},'missing_grid_points_between_adjacent_aligned_values':2,'issues':[{'index':2,'kind':'gap','missing':1},{'index':3,'kind':'duplicate'},{'index':4,'kind':'off_grid'}],'truncated':True,'valid':False})
ck(G,{'values':[-7,-2,3,8],'origin':3,'step':5,'limit':1},{'valid':True,'missing_grid_points_between_adjacent_aligned_values':0})
ck(G,{'values':[-1000000000,1000000000],'origin':0,'step':1,'limit':2},{'missing_grid_points_between_adjacent_aligned_values':1999999999,'issue_counts':{'gap':1,'duplicate':0,'backward':0,'off_grid':0}})
ck(G,{'values':[1,9],'origin':0,'step':5,'limit':10},{'missing_grid_points_between_adjacent_aligned_values':0,'issue_counts':{'gap':0,'duplicate':0,'backward':0,'off_grid':2}})
ck(B,{'opening':100,'movements':[25,-10,50],'reported':[125,115,164],'limit':1},{'closing_expected':165,'closing_reported':164,'mismatch_count':1,'mismatches':[{'index':2,'expected':165,'reported':164,'difference':-1}],'valid':False})
ck(B,{'opening':-5,'movements':[3,4,-2],'reported':[-2,2,0],'limit':2},{'valid':True,'closing_expected':0,'mismatch_count':0})
ck(B,{'opening':0,'movements':[1,1,1],'reported':[0,0,0],'limit':1},{'truncated':True,'mismatch_count':3,'mismatches':[{'index':0,'expected':1,'reported':0,'difference':-1}]})
ck(B,{'opening':1000000000,'movements':[1000000000,1000000000],'reported':[0,0],'limit':5},{'closing_expected':3000000000,'mismatch_count':2})
for a in [{'values':[0],'origin':0,'step':0,'limit':1},{'values':[True],'origin':0,'step':1,'limit':1},{'values':[0.5],'origin':0,'step':1,'limit':1},{'values':[0]*1001,'origin':0,'step':1,'limit':1},{'values':[0],'origin':0,'step':1,'limit':101},{'values':[0],'origin':0,'step':1,'limit':1,'extra':0}]:ck(G,a,status='REFUSED')
for a in [{'opening':0,'movements':[1],'reported':[1,2],'limit':1},{'opening':True,'movements':[1],'reported':[1],'limit':1},{'opening':0,'movements':[1000000001],'reported':[1],'limit':1},{'opening':0,'movements':[1],'reported':[1.1],'limit':1},{'opening':0,'movements':[],'reported':[],'limit':1},{'opening':0,'movements':[1],'reported':[1],'limit':0}]:ck(B,a,status='REFUSED')
pathlib.Path('COMPUTE_W14_PY.json').write_text(json.dumps(cases,indent=2));print(len(cases),'actual Python calls;',sum(c['status']=='EXECUTED' for c in cases),'executed')
