"""Independent timed-text grouping/segmentation checks. Synthetic spoken text, no media."""
from astral_transcript_web_ops import OPERATIONS
from fractions import Fraction
import json,random,re,sys
rng=random.Random(6040);cases=[]
def add(route,a,expected=None,check=None):
 status='REFUSED' if expected is None and check is None else 'EXECUTED'
 try:r=OPERATIONS[route](a)
 except (ValueError,TypeError,KeyError,OverflowError):r=None
 assert (r is None)==(status=='REFUSED'),(route,a,r)
 if expected is not None:assert r==expected,(route,a,r,expected)
 if check:check(r)
 cases.append({'route':route,'arguments':a,'status':status,'result':r})
def expected_transcript(cues,pause):
 groups=[];starts=[]
 for i,(s,e,t) in enumerate(cues):
  if i==0 or s-max(x[1] for x in cues[:i])>=pause:groups.append([]);starts.append(s)
  groups[-1].append(' '.join(t.split()))
 paragraphs=[' '.join(g) for g in groups]
 return dict(paragraphs=paragraphs,startsMs=starts,text='\n\n'.join(paragraphs))
def check_segment(r,s,d,w,l):
 c=r['cues'];assert r['count']==len(c) and c[0][0]==0 and c[-1][1]==d and len(c)<=128
 assert ''.join(''.join(t.split()) for _,_,t in c)==''.join(s.split())
 total=sum(len(t) for _,_,t in c);used=0
 for i,(a,b,t) in enumerate(c):
  assert a<b and (i==0 or a==c[i-1][1])
  assert 1<=len(t.split('\n'))<=l and max(map(len,t.split('\n')))<=w
  used+=len(t);assert b==round(Fraction(d*used,total)),(s,d,w,l,c,used,total,b,round(Fraction(d*used,total)))
add('caption.segment',{'text':'One two three four','durationMs':5000,'width':10,'lines':1},expected={'cues':[[0,2059,'One two'],[2059,5000,'three four']],'count':2})
add('caption.segment',{'text':'abcdefghijk xyz','durationMs':1400,'width':8,'lines':1},expected={'cues':[[0,747,'abcdefgh'],[747,1400,'ijk xyz']],'count':2}) # independent exact fixture
add('caption.transcript',{'cues':[[0,2000,'Start'],[1000,1100,'Nested'],[2100,3000,'Still close'],[4000,4500,'New paragraph']],'pauseMs':1000},expected={'paragraphs':['Start Nested Still close','New paragraph'],'startsMs':[0,4000],'text':'Start Nested Still close\n\nNew paragraph'})
for i in range(300):
 n=rng.randint(1,12);s=0;cues=[]
 for j in range(n):
  s+=rng.randint(0,1000);e=s+rng.randint(20,3000)
  cues.append([s,e,rng.choice(['Welcome to the test','Unicode café 🙂','First\nSecond','One\tTwo','Longer example'])])
 pause=rng.choice([0,100,500,1000,1500,360000000])
 add('caption.transcript',{'cues':cues,'pauseMs':pause},expected=expected_transcript(cues,pause))
 words=[rng.choice(['alpha','two','multilingual','café','🙂🙂🙂','with-hyphen','abc'*12,'one','a']) for _ in range(rng.randint(1,18))]
 s=rng.choice([' ','\t','\n','  ','\u00a0']).join(words);d=rng.randint(10000,900000);w=rng.randint(8,30);l=rng.randint(1,4)
 add('caption.segment',{'text':s,'durationMs':d,'width':w,'lines':l},check=lambda r:check_segment(r,s,d,w,l))
for route,a in [
 ('caption.transcript',{'cues':[[0,10,'A']],'pauseMs':-1}),
 ('caption.transcript',{'cues':[[0,10,'A'],[0,10,'']],'pauseMs':1}),
 ('caption.transcript',{'cues':[[2,10,'A'],[0,5,'B']],'pauseMs':1}),
 ('caption.transcript',{'cues':[[0,10,'A']]*129,'pauseMs':1}),
 ('caption.transcript',{'cues':[[0,10,'x'*513]],'pauseMs':1}),
 ('caption.segment',{'text':'One two','durationMs':1000,'width':7,'lines':1}),
 ('caption.segment',{'text':'One two','durationMs':0,'width':8,'lines':1}),
 ('caption.segment',{'text':'a '*3000,'durationMs':1,'width':8,'lines':1}),
 ('caption.segment',{'text':'abc '*3000,'durationMs':100000,'width':8,'lines':1}),
 ('caption.segment',{'text':'\x00','durationMs':1000,'width':8,'lines':1}),
 ('caption.segment',{'text':' ','durationMs':1000,'width':8,'lines':1}),
 ('caption.segment',{'text':'A','durationMs':1000,'width':8,'lines':False}),
 ]+[(r,{}) for r in OPERATIONS]:add(route,a)
if '--standalone' not in sys.argv:
 from pocket_executor import Executor
 e=Executor(http=lambda *a,**k:(_ for _ in ()).throw(AssertionError('network blocked')))
 for c in cases:
  r=e.run(c['route'],c['arguments'],'execute');assert r['status']==c['status'],(c,r)
  if c['status']=='EXECUTED':assert r['result']==c['result'],(c,r)
if len(sys.argv)>1 and not sys.argv[1].startswith('--'):open(sys.argv[1],'w').write(json.dumps(cases,ensure_ascii=False))
print(json.dumps({'cases':len(cases),'positive':sum(c['status']=='EXECUTED' for c in cases),'refused':sum(c['status']=='REFUSED' for c in cases)}))
