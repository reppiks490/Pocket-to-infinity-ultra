import calendar,datetime as dt,math,json,pathlib
from pocket_executor import Executor
e=Executor();assert len(e.routes)==873;cases=[]
def serial(s):return (dt.date.fromisoformat(s)-dt.date(1899,12,30)).days
def ck(n,args,expected=None,status="EXECUTED"):
 route='sheet.'+n.lower().replace('.','_');r=e.run(route,{'args':args},'execute');assert r['status']==status,(route,args,r)
 if status=="EXECUTED":assert isinstance(r['result']['value'],(float,int)) and math.isclose(r['result']['value'],expected,rel_tol=1e-12,abs_tol=1e-12),(route,args,r['result'],expected)
 cases.append({'route':route,'arguments':{'args':args},'status':status,'attempted':r['attempted'],'result':r.get('result')})
samples={
'DATE':[([2024,2,29],serial('2024-02-29')),([2000,1,1],serial('2000-01-01')),([2099,12,31],serial('2099-12-31'))],
'DATEVALUE':[([d],serial(d)) for d in ['2024-02-29','2000-01-01','2024-03-10']],
'DATEDIF':[(['2020-02-29','2024-02-29','Y'],4),(['2023-01-01','2024-02-01','M'],13),(['2024-02-28','2024-03-01','D'],2)],
'DAYS360':[(['2024-01-31','2024-02-29',True],29),(['2024-01-01','2024-02-01',False],30),(['2024-01-15','2024-02-15',True],30)],
'EDATE':[(['2024-01-31',1],serial('2024-02-29')),(['2024-03-31',-1],serial('2024-02-29')),(['2023-12-15',2],serial('2024-02-15'))],
'EOMONTH':[(['2024-01-15',1],serial('2024-02-29')),(['2024-03-03',-1],serial('2024-02-29')),(['2023-12-01',0],serial('2023-12-31'))],
'ISOWEEKNUM':[([d],dt.date.fromisoformat(d).isocalendar().week) for d in ['2024-01-01','2021-01-01','2025-12-29']],
'NETWORKDAYS':[(['2024-03-01','2024-03-05'],3),(['2024-03-08','2024-03-12'],3),(['2024-03-01','2024-03-05',['2024-03-04']],2)],
'NETWORKDAYS.INTL':[(['2024-03-01','2024-03-05',7],3),(['2024-03-01','2024-03-05',1],3),(['2024-03-01','2024-03-01',7],0)],
'WEEKNUM':[(['2024-01-01',2],1),(['2024-01-07',1],2),(['2024-01-08',2],2)],
'WORKDAY':[(['2024-03-01',2],serial('2024-03-05')),(['2024-03-11',-1],serial('2024-03-08')),(['2024-03-08',1],serial('2024-03-11'))],
'WORKDAY.INTL':[(['2024-03-01',2,7],serial('2024-03-04')),(['2024-03-07',1,7],serial('2024-03-10')),(['2024-03-08',1,1],serial('2024-03-11'))],
'YEARFRAC':[(['2024-01-01','2024-07-01',3],182/365),(['2024-01-01','2024-02-01',2],31/360),(['2024-01-15','2024-02-15',4],30/360)]
}
for n,ss in samples.items():
 for a,v in ss:ck(n,a,v)
 ck(n,[],status="REFUSED")
 ck(n,[{}],status="REFUSED")
for n,a in [('DATE',[2024,2,30]),('DATEVALUE',['02/29/2024']),('DATEDIF',['2024-01-02','2024-01-01','D']),('EDATE',['2024-01-01',121]),('NETWORKDAYS',['2024-01-01','2024-01-03',['2024-02-30']]),('WORKDAY',['2024-01-01',2001]),('YEARFRAC',['2024-01-01','2024-02-01',9])]:ck(n,a,status="REFUSED")
pathlib.Path('F_CALENDAR_W45_PY.json').write_text(json.dumps(cases,indent=2));print(len(cases),'cases; 39 independent calendar comparisons, 33 refusals')
