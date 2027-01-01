"""Bounded explicit Markdown mark inventory. No link resolution, networking or file I/O."""
import re
from w6_document_views import _text,fence_inventory
from w14_data_audit import integer

ID=r'[A-Za-z0-9_-]{1,64}'
def eligible(a):
 lines=_text(a,['text','limit']);limit=integer(a['limit'],1,100)
 blocked=set()
 for b in fence_inventory({'text':a['text']})['blocks']:blocked.update(range(b['start_line'],(b['end_line'] or len(lines))+1))
 return [(i,re.sub(r'`[^`]*`','',l)) for i,l in enumerate(lines,1) if i not in blocked and not l.startswith(('    ','\t'))],limit

def references(a,footnotes=False):
 rows,limit=eligible(a);defs={};dupes=[];uses=[]
 definition=re.compile(r'^ {0,3}\['+ (r'\^' if footnotes else '')+'('+ID+r')\]:[ \t]*')
 ref=re.compile(r'(?<!\\)\[\^('+ID+r')\]' if footnotes else r'(?<![!\\])\[[^\[\]\n]{1,200}\]\[('+ID+r')\]')
 for i,l in rows:
  m=definition.match(l)
  if m:
   k=m[1].lower()
   if k in defs:dupes.append({'id':k,'line':i,'first_line':defs[k]})
   else:defs[k]=i
   continue
  for m in ref.finditer(l):uses.append({'id':m[1].lower(),'line':i})
 missing=[x for x in uses if x['id'] not in defs];used={u['id'] for u in uses}
 unused=[{'id':k,'line':i} for k,i in defs.items() if k not in used]
 return {'definitions':len(defs),'references':len(uses),'missing_count':len(missing),'duplicate_count':len(dupes),'unused_count':len(unused),'missing':missing[:limit],'duplicates':dupes[:limit],'unused':unused[:limit],'truncated':any(len(v)>limit for v in (missing,dupes,unused)),'scope':'EXPLICIT_ASCII_IDS_CASE_INSENSITIVE_SIMPLE_INLINE_CODE_AND_TOP_LEVEL_FENCES_SKIPPED_NOT_FULL_MARKDOWN_PARSE','valid':not (missing or dupes)}
def reference_audit(a):return references(a)
def footnote_audit(a):return references(a,True)
def image_inventory(a):
 rows,limit=eligible(a);items=[]
 rx=re.compile(r'(?<!\\)!\[([^\[\]\n]{0,200})\]\([ \t]*<?([^\x00-\x20\x7f<>()]{1,500})>?(?:[ \t]+"[^"\n]{0,200}")?[ \t]*\)')
 for i,l in rows:
  for m in rx.finditer(l):
   target=m[2];kind='external' if re.match(r'^[A-Za-z][A-Za-z0-9+.-]*:',target) or target.startswith('//') else 'relative'
   items.append({'line':i,'alt':m[1],'target':target,'kind':kind,'missing_alt':not m[1].strip(' \t')})
 return {'count':len(items),'missing_alt_count':sum(x['missing_alt'] for x in items),'items':items[:limit],'truncated':len(items)>limit,'scope':'EXPLICIT_INLINE_IMAGE_MARKERS_ONLY_TARGETS_NEVER_FETCHED'}
