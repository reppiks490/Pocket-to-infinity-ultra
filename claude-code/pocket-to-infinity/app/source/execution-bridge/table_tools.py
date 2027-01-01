"""Bounded Markdown table subset, original implementation. No external I/O."""
import re
def _string(s,n=1000):
 if type(s)is not str or len(s)>n or any(ord(c)<32 or 0x7f<=ord(c)<=0x9f for c in s):raise ValueError('invalid table cell')
 return s
def _row(line):
 # Pipes delimit; escaped pipe/backslash are literal. Strict subset excludes
 # multiline cells, code-span pipe suppression, embedded markup interpretation.
 line=line.strip()
 if not line.startswith('|') or not line.endswith('|'):raise ValueError('outer pipes required')
 cells=[];buf=[];esc=False
 for ch in line[1:]:
  if esc:
   if ch not in ('|','\\'):raise ValueError('unsupported escape')
   buf.append(ch);esc=False
  elif ch=='\\':esc=True
  elif ch=='|':cells.append(_string(''.join(buf).strip()));buf=[]
  else:buf.append(ch)
 if esc or buf:raise ValueError('unterminated row')
 return cells
def parse(a):
 if type(a)is not dict or set(a)!={'text'} or type(a['text'])is not str or len(a['text'])>8000:raise ValueError('fields')
 lines=re.split(r'\r\n|\r|\n',a['text'].strip())
 if not 2<=len(lines)<=102:raise ValueError('row bounds')
 rows=[_row(line) for line in lines];header=rows[0];n=len(header)
 if not 1<=n<=20 or any(not s for s in header) or len(set(header))!=n or any(len(r)!=n for r in rows):raise ValueError('width or header')
 align=[]
 for x in rows[1]:
  if not re.fullmatch(r':?-{3,}:?',x):raise ValueError('alignment delimiter')
  align.append('center' if x.startswith(':') and x.endswith(':') else 'left' if x.startswith(':') else 'right' if x.endswith(':') else 'default')
 return {'header':header,'alignment':align,'rows':rows[2:],'row_count':len(rows)-2,'column_count':n}
def render(a):
 if type(a)is not dict or set(a)!={'header','alignment','rows'}:raise ValueError('fields')
 h=a['header'];al=a['alignment'];rows=a['rows']
 if type(h)is not list or not 1<=len(h)<=20 or type(al)is not list or len(al)!=len(h) or type(rows)is not list or len(rows)>100:raise ValueError('shape')
 n=len(h)
 for r in [h,*rows]:
  if type(r)is not list or len(r)!=n:raise ValueError('width')
  for x in r:
   _string(x)
   if x!=x.strip():raise ValueError('edge whitespace is not lossless')
 if any(not x for x in h) or len(set(h))!=n:raise ValueError('headers')
 fmt={'default':'---','left':':---','right':'---:','center':':---:'}
 if any(type(x)is not str or x not in fmt for x in al):raise ValueError('alignment')
 esc=lambda x:x.replace('\\','\\\\').replace('|','\\|')
 line=lambda r:'| '+' | '.join(esc(x) for x in r)+' |'
 result='\n'.join([line(h),line([fmt[x] for x in al]),*(line(x) for x in rows)])
 if len(result)>8000:raise ValueError('output size')
 return {'text':result,'row_count':len(rows),'column_count':n}
def chunk(a):
 """Paragraph-aware deterministic ranges with Unicode code-point offsets."""
 if type(a)is not dict or set(a)!={'text','max_chars'} or type(a['text'])is not str or len(a['text'])>8000 or type(a['max_chars'])is not int or not 32<=a['max_chars']<=1000:raise ValueError('bounds')
 t=a['text'];limit=a['max_chars'];out=[];start=0
 while start<len(t):
  end=min(start+limit,len(t));cut=end
  if end<len(t):
   lo=start+max(1,limit//2);seg=t[lo:end]; matches=list(re.finditer(r'\n\n|\n| ',seg))
   if matches:cut=lo+matches[-1].end()
  out.append({'start':start,'end':cut,'text':t[start:cut]});start=cut
 return {'chunks':out,'count':len(out),'offset_unit':'unicode_code_points'}
