"""Independent timed text tests; all dialogue authored for synthetic fixtures."""
from decimal import Decimal,ROUND_HALF_EVEN
from fractions import Fraction
from caption_ops import OPERATIONS
import random,json,sys
rng=random.Random(313);cases=[]
def add(route,args,expected=None):
 status='REFUSED' if expected is None else 'EXECUTED'
 try:actual=OPERATIONS[route](args)
 except (ValueError,TypeError,KeyError,OverflowError):actual=None
 assert actual==expected,(route,args,actual,expected)
 cases.append({'route':route,'arguments':args,'status':status,'result':expected})
def rnd(n,d,p):return float((Decimal(n)/Decimal(d)).quantize(Decimal(1).scaleb(-p),rounding=ROUND_HALF_EVEN))
for _ in range(150):
 d=rng.randint(250,1000);base=sorted(rng.sample(range(d-80),7));rows=[[x,x+rng.randint(1,min(80,d-x)),'A small test.'] for x in base]
 timeline=[sum(a<=i<b for a,b,_ in rows) for i in range(d)]
 busy=sum(n>0 for n in timeline);overlap=sum(n>1 for n in timeline);gaps=[];i=0;mingap=rng.randint(0,25)
 while i<d:
  if timeline[i]:i+=1;continue
  p=i
  while i<d and timeline[i]==0:i+=1
  if i-p>=mingap:gaps.append([p,i])
 add('caption.coverage',{'cues':rows,'duration_ms':d,'minimum_gap':mingap},{'occupied_ms':busy,'overlap_ms':overlap,'silence_ms':d-busy,'peak':max(timeline),'duration_ms':d,'coverage_percent':rnd(100*busy,d,3),'words':21,'words_per_covered_minute':rnd(60000*21,busy,2),'gaps':gaps})
 s,e=sorted(rng.sample(range(d+1),2));rebase=rng.choice([True,False]);shift=s if rebase else 0;out=[];kept=[]
 for i,(a,b,t) in enumerate(rows,1):
  ints=[x for x in range(a,b) if s<=x<e]
  if ints:out.append([min(ints)-shift,max(ints)+1-shift,t]);kept.append(i)
 add('caption.cut',{'cues':rows,'start_ms':s,'end_ms':e,'rebase':rebase},{'cues':out,'kept':kept,'duration_ms':e-s} if out else None)
for _ in range(150):
 g=rng.randint(0,20);step=rng.randint(100,300);start=rng.randint(0,500);rows=[[start+i*step,start+i*step+step+50,'Sample line.'] for i in range(4)]
 out=[[a,a+step-g,t] for a,b,t in rows[:-1]]+[rows[-1]]
 add('caption.clear_overlaps',{'cues':rows,'gap_ms':g,'min_duration_ms':10},{'cues':out,'changed':[1,2,3],'removed_ms':3*(50+g)})
for _ in range(150):
 n,d=rng.choice([(24,1),(25,1),(30,1),(30000,1001),(24000,1001),(60,1),(240,1)])
 s=rng.randint(0,300000000);e=s+rng.randint(200,30000);text='Another sample.'
 def near(v):return int(v+Fraction(1,2))
 a,b=(near(Fraction(t*n,1000*d)) for t in (s,e));x,y=(near(Fraction(t*1000*d,n)) for t in (a,b))
 add('caption.frames',{'cues':[[s,e,text]],'numerator':n,'denominator':d},{'cues':[[x,y,text]],'frames':[[a,b]],'max_error_ms':max(abs(x-s),abs(y-e)),'numerator':n,'denominator':d})
# Known overlap example and exact tie rounding.
add('caption.coverage',{'cues':[[0,1,'A']], 'duration_ms':3200,'minimum_gap':0},{'occupied_ms':1,'overlap_ms':0,'silence_ms':3199,'peak':1,'duration_ms':3200,'coverage_percent':0.031,'words':1,'words_per_covered_minute':60000.0,'gaps':[[1,3200]]})
for r,a in [('caption.coverage',{'cues':[], 'duration_ms':0,'minimum_gap':0}),('caption.coverage',{'cues':[[0,2,'A']], 'duration_ms':1,'minimum_gap':0}),('caption.cut',{'cues':[[0,2,'A']], 'start_ms':2,'end_ms':3,'rebase':True}),('caption.clear_overlaps',{'cues':[[0,20,'A'],[10,30,'B']],'gap_ms':0,'min_duration_ms':20}),('caption.frames',{'cues':[[0,1,'A']],'numerator':24,'denominator':1}),('caption.frames',{'cues':[[0,100,'A']],'numerator':0,'denominator':1}),('caption.cut',{'cues':[[0,2,'-->']],'start_ms':0,'end_ms':2,'rebase':True}),('caption.coverage',{'cues':[[0,2,'A']]*129,'duration_ms':0,'minimum_gap':0})]+[(r,{}) for r in OPERATIONS]:add(r,a)
if len(sys.argv)>1:open(sys.argv[1],'w').write(json.dumps(cases,ensure_ascii=False))
print(json.dumps({'cases':len(cases),'positive':sum(c['status']=='EXECUTED' for c in cases),'refused':sum(c['status']=='REFUSED' for c in cases)}))
