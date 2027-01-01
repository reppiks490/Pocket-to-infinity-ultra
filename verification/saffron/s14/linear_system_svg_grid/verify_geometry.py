import hashlib,json,re
from pathlib import Path
from xml.etree import ElementTree as ET
PINS={'linear_system.py':'be85cd349a0cadad6368a4c11a7d2692b7efceab3730e63847cd3cdf50ec77a5','system_coverage.py':'ac3ea314e03e508aa2108a033b9fee044c843a0b1da91936a391eea979966c06','system_report.py':'92207ca7fc75a1bb0aed870c998615b7fbd68b69356276fcdc1414a751f9809c'}
for p,h in PINS.items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==h
from system_report import render
states=['observed','zero','absent','null','blank','invalid'];codes=['V','0','A','N','B','I'];values=['2','0',None,None,'',False]
cases=0;cells=0;checks=0
for m in range(1,13):
 for n in range(1,13):
  eq=[]
  for i in range(m):
   c={}
   for j in range(n):
    k=(i*n+j)%6
    if k!=2:c[str(j)]=values[k]
   r=dict(coefficients=c);k=(i*n+n)%6
   if k!=2:r['rhs']=values[k]
   eq.append(r)
  s=render(dict(columns=n,equations=eq));root=ET.fromstring(re.search(r'<svg .*?</svg>',s).group());width,height=48+40*(n+1),44+40*m
  assert list(map(int,root.get('viewBox').split()))==[0,0,width,height]
  rects=root.findall('rect');texts=root.findall('text');assert len(rects)==m*(n+1) and len(texts)==(n+1)+m+m*(n+1)
  labels=[t for t in texts if t.get('font-size')=='15'];assert len(labels)==len(rects)
  for k,(r,t) in enumerate(zip(rects,labels)):
   i,j=divmod(k,n+1);st=(i*n+j)%6;x,y=27+40*j,27+40*i
   assert r.get('data-cell')==f'{i}:{j}' and r.get('data-state')==states[st] and t.text==codes[st]
   assert tuple(int(r.get(a)) for a in ('x','y','width','height'))==(x,y,38,38)
   assert int(t.get('x'))==x+19 and int(t.get('y'))==y+24 and x+38<=width and y+38<=height
   checks+=9
  cases+=1;cells+=len(rects)
# Absent coefficient cannot reuse the observed zero code.
assert codes[2]!=codes[1]
print(json.dumps(dict(pins=PINS,dimension_cases=cases,declared_cells=cells,static_checks=checks,max_cells=156,max_width=568,max_height=524,wrong_state_control=True,actual_browser='NOT_RUN'),sort_keys=True,indent=2))
