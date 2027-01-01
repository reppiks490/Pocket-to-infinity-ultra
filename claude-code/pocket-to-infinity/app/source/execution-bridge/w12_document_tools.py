"""Deterministic line diagnostics and explicit Markdown blockquote inventory."""
import re
from w6_document_views import _text,fence_inventory

def line_deduplicate(a):
 lines=_text(a,['text']);seen={};out=[];duplicates=[]
 if len(lines)>1000:raise ValueError('line budget')
 for i,line in enumerate(lines,1):
  if line in seen:duplicates.append({'line':i,'first_line':seen[line]})
  else:seen[line]=i;out.append(line)
 return {'text':'\n'.join(out),'total_lines':len(lines),'unique_lines':len(out),'duplicates':duplicates,'scope':'EXACT_CASE_SENSITIVE_LINES_FIRST_OCCURRENCE_LF_NORMALIZED'}

def line_length_audit(a):
 lines=_text(a,['text','max_length','limit']);n=a['max_length'];limit=a['limit']
 if type(n) not in (int,float) or not float(n).is_integer() or not 1<=n<=4000 or type(limit) not in (int,float) or not float(limit).is_integer() or not 1<=limit<=100:raise ValueError('bounds')
 n,limit=int(n),int(limit);lengths=[len(x) for x in lines];issues=[{'line':i,'length':v} for i,v in enumerate(lengths,1) if v>n]
 return {'total_lines':len(lines),'longest':max(lengths),'violation_count':len(issues),'violations':issues[:limit],'truncated':len(issues)>limit,'scope':'UNICODE_CODE_POINTS_NOT_DISPLAY_WIDTH'}

def blockquotes(a):
 lines=_text(a,['text']);blocked=set()
 for b in fence_inventory(a)['blocks']:blocked.update(range(b['start_line'],(b['end_line'] or len(lines))+1))
 out=[];cur=None
 for i,line in enumerate(lines,1):
  m=re.fullmatch(r' {0,3}>[ \t]?(.*)',line) if i not in blocked else None
  if m:
   if cur is None:cur={'start_line':i,'end_line':i,'lines':[]}
   cur['end_line']=i;cur['lines'].append(m.group(1))
  elif cur:
   out.append(cur);cur=None
   if len(out)>200:raise ValueError('quote budget')
 if cur:out.append(cur)
 if len(out)>200:raise ValueError('quote budget')
 for b in out:b['text']='\n'.join(b.pop('lines'))
 return {'blocks':out,'count':len(out),'scope':'EXPLICIT_TOP_LEVEL_GREATER_THAN_MARKERS_OUTSIDE_TOP_LEVEL_FENCES'}
