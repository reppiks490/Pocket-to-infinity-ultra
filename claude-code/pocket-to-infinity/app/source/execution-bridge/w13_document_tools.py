"""Bounded local document inspection; no file, provider or tool access."""
import re
from w6_document_views import _text, fence_inventory

def whitespace_audit(a):
    lines=_text(a,['text','limit'])
    limit=a['limit']
    if type(limit) not in (int,float) or not float(limit).is_integer() or not 1<=limit<=100: raise ValueError('limit')
    raw=a['text']
    counts={'crlf':raw.count('\r\n'),'cr':raw.count('\r')-raw.count('\r\n'),'lf':raw.count('\n')-raw.count('\r\n')}
    issues=[]
    for i,l in enumerate(lines,1):
        trailing=len(l)-len(l.rstrip(' \t'))
        tabs=l.count('\t')
        if trailing or tabs: issues.append({'line':i,'trailing_ascii_whitespace':trailing,'tabs':tabs})
    return {'line_endings':counts,'mixed_line_endings':sum(v>0 for v in counts.values())>1,'total_lines':len(lines),'issue_count':len(issues),'issues':issues[:int(limit)],'truncated':len(issues)>limit,'scope':'ASCII_SPACE_AND_TAB_ONLY_CR_LF_CRLF'}

def list_inventory(a):
    lines=_text(a,['text','limit'])
    limit=a['limit']
    if type(limit) not in (int,float) or not float(limit).is_integer() or not 1<=limit<=100:raise ValueError('limit')
    blocked=set()
    for b in fence_inventory({'text':a['text']})['blocks']:
        blocked.update(range(b['start_line'],(b['end_line'] or len(lines))+1))
    items=[]
    for i,l in enumerate(lines,1):
        if i in blocked:continue
        m=re.fullmatch(r'( {0,3})([-+*]|[0-9]{1,9}[.)])[ \t]+(.*)',l)
        if m and m[3].strip(' \t'):
            items.append({'line':i,'indent':len(m[1]),'marker':m[2],'kind':'ordered' if m[2][0].isdigit() else 'unordered','text':m[3]})
    return {'total_lines':len(lines),'count':len(items),'items':items[:int(limit)],'truncated':len(items)>limit,'scope':'EXPLICIT_TOP_LEVEL_LIST_MARKERS_OUTSIDE_FENCES_NOT_FULL_MARKDOWN_PARSE'}
