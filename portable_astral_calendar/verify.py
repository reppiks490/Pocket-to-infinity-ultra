"""Independent known-answer and boundary cases for the six selected Astral ports."""
import json,sys,random
from datetime import date,timedelta
from calendar import monthrange
from decimal import Decimal
from calendar_ops import OPERATIONS
rng=random.Random(16216);cases=[]
def add(route,args,expected=None):
 status='REFUSED' if expected is None else 'EXECUTED'
 try: actual=OPERATIONS[route](args)
 except (ValueError,TypeError,OverflowError,KeyError): actual=None
 assert actual==expected,(route,args,actual,expected)
 cases.append(dict(route=route,arguments=args,status=status,result=expected))
# Excel known independent epoch anchors and serial 60; Gregorian controls.
add('calendar.excel_dates',{'serials':[0,1,59,60,61,61.5,25569],'system':1900},{'dates':['1899-12-31T00:00:00.000','1900-01-01T00:00:00.000','1900-02-28T00:00:00.000',None,'1900-03-01T00:00:00.000','1900-03-01T12:00:00.000','1970-01-01T00:00:00.000'],'fictitious':[3]})
add('calendar.excel_dates',{'serials':[0,1,59,60,24107],'system':1904},{'dates':['1904-01-01T00:00:00.000','1904-01-02T00:00:00.000','1904-02-29T00:00:00.000','1904-03-01T00:00:00.000','1970-01-01T00:00:00.000'],'fictitious':[]})
for _ in range(100):
 d=date(1950,1,1)+timedelta(days=rng.randrange(55000));system=rng.choice([1900,1904])
 serial=(d-date(1900,3,1)).days+61 if system==1900 else (d-date(1904,1,1)).days
 add('calendar.excel_dates',{'serials':[serial,serial+.25,serial+.5,serial+.75],'system':system},{'dates':[d.isoformat()+t for t in ['T00:00:00.000','T06:00:00.000','T12:00:00.000','T18:00:00.000']],'fictitious':[]})
# Slash-date controls use independent concrete Gregorian date construction.
for _ in range(120):
 a,b,y=rng.randrange(0,35),rng.randrange(0,35),rng.choice([0,1900,2000,2024,2025,9999])
 def valid(m,d):
  try: date(y,m,d);return True
  except ValueError:return False
 df,mf=valid(b,a),valid(a,b)
 g={k:[] for k in ('ambiguous','dayFirstOnly','monthFirstOnly','invalid','same')}
 g['same' if df and mf and a==b else 'ambiguous' if df and mf else 'dayFirstOnly' if df else 'monthFirstOnly' if mf else 'invalid']=[0]
 add('calendar.date_ambiguity',{'samples':[f'{a}/{b}/{y:04}']},g)
for _ in range(100):
 origin=date(2024,1,1)+timedelta(days=rng.randrange(365));n=rng.randrange(1,20);m=rng.randrange(1,20);gap=rng.randrange(2,12)
 second=origin+timedelta(days=n-1+gap);v=[(origin+timedelta(days=i)).isoformat() for i in range(n)]+[(second+timedelta(days=i)).isoformat() for i in range(m)];d=v[0];rng.shuffle(v)
 add('calendar.date_runs',{'dates':v+[d]},{'runs':[[origin.isoformat(),(origin+timedelta(days=n-1)).isoformat(),n],[second.isoformat(),(second+timedelta(days=m-1)).isoformat(),m]],'duplicates':1,'longest':max(n,m)})
origin=date(2024,1,1);lengths=[4,4,5]*4
for extra in [False,True]:
 start=0
 for i,n in enumerate(lengths):
  for w in range(n+int(extra and i==11)):
   d=origin+timedelta(days=7*(start+w)+6)
   add('calendar.retail_445',{'start':origin.isoformat(),'day':d.isoformat(),'extra_week':extra},{'week':start+w+1,'period':i+1,'quarter':i//3+1,'weekOfPeriod':w+1,'periodStart':(origin+timedelta(days=7*start)).isoformat()})
  start+=n
for _ in range(100):
 n=rng.randrange(1,6);pattern=[str(i) for i in range(n)];deltas=[-n,0,n,1-n,1,n+1];phases=[0,0,0,1%n,1%n,1%n];labels=[pattern[x] for x in phases]
 add('calendar.rotation',{'anchor':origin.isoformat(),'pattern':pattern,'dates':[(origin+timedelta(days=x)).isoformat() for x in deltas]},{'shifts':labels,'phase':phases,'counts':{x:labels.count(x) for x in set(labels)}})
for _ in range(100):
 d,h,m,s=[rng.randrange(10) for _ in range(4)];sign=rng.choice(['','-']);exp=d*86400+h*3600+m*60+s+.5
 add('calendar.duration',{'duration':f'{sign}P{d}DT{h}H{m}M{s}.5S'},{'seconds':-exp if sign else exp})
for route,args in [
 ('calendar.excel_dates',{'serials':[-1],'system':1900}),('calendar.excel_dates',{'serials':[1],'system':1901}),('calendar.excel_dates',{'serials':[True],'system':1900}),('calendar.excel_dates',{'serials':[3000000],'system':1900}),
 ('calendar.date_ambiguity',{'samples':[3]}),('calendar.date_ambiguity',{'samples':['x'*25]}),
 ('calendar.date_runs',{'dates':['1900-02-29']}),('calendar.date_runs',{'dates':['2024-01-01']*513}),
 ('calendar.retail_445',{'start':'2024-01-01','day':'2024-12-30','extra_week':False}),('calendar.retail_445',{'start':'2024-01-01','day':'2023-12-31','extra_week':True}),('calendar.retail_445',{'start':'2024-01-01','day':'2024-01-01','extra_week':1}),
 ('calendar.rotation',{'anchor':'2024-01-02','pattern':[],'dates':[]}),('calendar.rotation',{'anchor':'2024-01-02','pattern':[''],'dates':[]}),
 ('calendar.duration',{'duration':'P1M'}),('calendar.duration',{'duration':'PT'}),('calendar.duration',{'duration':'P1Y'}),
 ]+[(r,{}) for r in OPERATIONS]:add(route,args)
if len(sys.argv)>1:open(sys.argv[1],'w').write(json.dumps(cases,ensure_ascii=False))
print(json.dumps({'cases':len(cases),'positive':sum(c['status']=='EXECUTED' for c in cases),'refused':sum(c['status']=='REFUSED' for c in cases)}))
