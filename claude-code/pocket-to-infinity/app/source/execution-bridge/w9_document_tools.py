"""Original deterministic ATX Markdown sections and literal line context."""
import re
from w6_document_views import _text, fence_inventory
def headings(text,lines):
 blocks=fence_inventory({'text':text})['blocks'];blocked=set()
 for b in blocks:blocked.update(range(b['start_line'],(b['end_line'] or len(lines))+1))
 hs=[]
 for i,line in enumerate(lines,1):
  if i in blocked:continue
  m=re.fullmatch(r' {0,3}(#{1,6})(?:[ \t]+(.*)|$)',line)
  if m:
   title=re.sub(r'[ \t]+#+[ \t]*$','',m.group(2) or '').strip(' \t')
   hs.append({'line':i,'level':len(m.group(1)),'title':title})
   if len(hs)>500:raise ValueError('heading limit')
 return hs
def section(a):
 lines=_text(a,['text','heading_line']);line=a['heading_line']
 if type(line) not in (int,float) or not float(line).is_integer() or not 1<=line<=len(lines):raise ValueError('heading line')
 line=int(line);hs=headings(a['text'],lines);i=next((j for j,h in enumerate(hs) if h['line']==line),None)
 if i is None:raise ValueError('not an ATX heading')
 h=hs[i];end=next((x['line']-1 for x in hs[i+1:] if x['level']<=h['level']),len(lines))
 return {'heading':h,'end_line':end,'text':'\n'.join(lines[line-1:end]),'scope':'ATX_SECTION_INCLUDING_NESTED_HEADINGS_OUTSIDE_FENCES'}
def heading_audit(a):
 lines=_text(a,['text']);hs=headings(a['text'],lines);issues=[];prev=0
 for h in hs:
  if h['level']>prev+1:issues.append({'line':h['line'],'kind':'level_gap','from_level':prev,'to_level':h['level']})
  if not h['title']:issues.append({'line':h['line'],'kind':'empty_heading'})
  prev=h['level']
 return {'headings':len(hs),'issues':issues,'issue_count':len(issues),'scope':'ATX_HEADING_LEVELS_OUTSIDE_FENCES'}
def line_context(a):
 lines=_text(a,['text','needle','radius','limit']);needle=a['needle'];radius=a['radius'];limit=a['limit']
 if type(needle)is not str or not 1<=len(needle)<=120 or '\n' in needle or '\r' in needle or '\0' in needle or type(radius) not in (int,float) or not float(radius).is_integer() or not 0<=radius<=5 or type(limit) not in (int,float) or not float(limit).is_integer() or not 1<=limit<=50:raise ValueError('context fields')
 radius,limit=int(radius),int(limit)
 matches=[i for i,l in enumerate(lines,1) if needle in l];selected=matches[:limit];windows=[]
 for i in selected:
  start,end=max(1,i-radius),min(len(lines),i+radius)
  if windows and start<=windows[-1]['end_line']+1:windows[-1]['end_line']=max(windows[-1]['end_line'],end)
  else:windows.append({'start_line':start,'end_line':end})
 for w in windows:w['text']='\n'.join(lines[w['start_line']-1:w['end_line']])
 return {'match_lines':selected,'total_matches':len(matches),'truncated':len(matches)>limit,'windows':windows,'scope':'CASE_SENSITIVE_LITERAL_LINE_CONTEXT'}
