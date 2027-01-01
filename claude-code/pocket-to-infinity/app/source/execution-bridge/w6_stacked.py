"""Original editable stacked progress bars; local pure function."""
import re
COLORS=['#22d3ee','#a78bfa','#f59e0b','#34d399']
def stacked(a):
 if not isinstance(a,dict) or set(a)!= {'labels','series','values'}:raise ValueError('fields')
 labels,series,values=(a[k] for k in ('labels','series','values'))
 def labels_ok(x,n):
  return isinstance(x,list) and 1<=len(x)<=n and all(type(s)is str and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9 ._/-]{0,10}',s) for s in x) and len(set(x))==len(x)
 if not labels_ok(labels,8) or not labels_ok(series,4):raise ValueError('labels')
 if not isinstance(values,list) or len(values)!=len(labels):raise ValueError('rows')
 if any(not isinstance(row,list) or len(row)!=len(series) or any(type(v) not in (int,float) or not 0<=v<=100 or int(v)!=v for v in row) or sum(row)>100 for row in values):raise ValueError('values')
 h=72+len(labels)*42
 parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="640" height="{h}" viewBox="0 0 640 {h}">', f'<rect width="640" height="{h}" rx="8" fill="#0f172a"/>','<g font-family="sans-serif" font-size="12" fill="#f1f5f9">']
 for i,(label,row) in enumerate(zip(labels,values)):
  y=36+i*42; x=160
  parts += [f'<text x="14" y="{y+16}">{label}</text>',f'<rect x="160" y="{y}" width="400" height="24" rx="3" fill="#334155"/>']
  for j,v in enumerate(row):
   v=int(v)
   if v:
    parts.append(f'<rect x="{x}" y="{y}" width="{4*v}" height="24" fill="{COLORS[j]}"/>')
    x+=4*v
  parts.append(f'<text x="570" y="{y+16}">{int(sum(row))}%</text>')
 for j,label in enumerate(series):
  x=14+j*155
  parts.extend([f'<rect x="{x}" y="{h-20}" width="12" height="12" fill="{COLORS[j]}"/>',f'<text x="{x+18}" y="{h-10}">{label}</text>'])
 parts.append('</g></svg>')
 return {'svg':''.join(parts),'width':640,'height':h,'totals':[int(sum(row)) for row in values]}
