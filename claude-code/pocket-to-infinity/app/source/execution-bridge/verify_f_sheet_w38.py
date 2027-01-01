import copy,json,pathlib
from pocket_executor import Executor
e=Executor();assert len(e.routes)==829;cases=[]
def ck(name,args,expected=None,status='EXECUTED'):
 k='sheet.'+name
 r=e.run(k,{'args':args},'execute');assert r['status']==status,(k,args,r)
 if status=='EXECUTED':assert r['result']['value']==expected,(k,r)
 else:assert not r['attempted'],r
 cases.append({'route':k,'arguments':{'args':copy.deepcopy(args)},'status':status,'result':r.get('result')})
samples=json.load(open('galaxy/examples.json'))
vals={'sumif':3,'sumifs':2,'countifs':1,'maxifs':8,'minifs':4,'averageifs':12,'aggregate':2,'dget':14,'hlookup':2,'vlookup':2}
for n,x in vals.items():ck(n,samples['sheet.'+n]['args'],x)
for args,x in [([[1,2,3],'>1'],5),([[1,2,3],'=2'],2),([['a','b','a'],'a',[3,5,7]],10)]:ck('sumif',args,x)
ck('sumifs',[[10,20,30],[1,2,3],'>1',['a','b','a'],'a'],30)
ck('countifs',[[1,2,3],'>1',['a','b','a'],'a'],1)
ck('maxifs',[[10,4,8],[1,2,3],'>1'],8);ck('minifs',[[10,4,8],[1,2,3],'>1'],4);ck('averageifs',[[10,4,8],[1,2,3],'>1'],6)
ck('hlookup',['B',[['A','B'],[10,20]],2,False],20)
ck('vlookup',['B',[['A',10],['B',20]],2,False],20)
for name,args in [('sumif',[]),('sumif',[[1,2],True]),('sumif',[[1]*65,'>0']),('sumifs',[[1,2],[1,2],{'op':'>1'}]),('countifs',[[1],{'url':'https://example.com'}]),('maxifs',[[1],[1],True]),('aggregate',[1,4,[1e13]]),('dget',[[],1,{},1]),('vlookup',[{},[[1,2]],2]),('hlookup',[1,[[1,2]],'2'])]:ck(name,args,status='REFUSED')
pathlib.Path('F_SHEET_W38_PY.json').write_text(json.dumps(cases,indent=2));print(len(cases),'Python cases; 20 executed, 10 input refusals')
