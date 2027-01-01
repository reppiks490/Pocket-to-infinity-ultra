import re

def _text(a, keys):
    if not isinstance(a, dict) or set(a) != set(keys):
        raise ValueError('fields')
    t=a['text']
    if not isinstance(t,str) or len(t.encode('utf-8'))>32000 or '\x00' in t:
        raise ValueError('text')
    return t.replace('\r\n','\n').replace('\r','\n').split('\n')

def fence_inventory(a):
    lines=_text(a,['text'])
    blocks=[]; opened=None
    for idx,line in enumerate(lines,1):
        if opened is None:
            m=re.fullmatch(r' {0,3}(`{3,}|~{3,})([^\n]*)',line)
            if not m: continue
            token,info=m.groups()
            if token[0]=='`' and '`' in info: continue
            if len(blocks)>=200: raise ValueError('too many fenced blocks')
            opened={'start_line':idx,'marker':token[0],'length':len(token),'info':info.strip(' \t')}
        elif re.fullmatch(r' {0,3}'+re.escape(opened['marker'])+'{'+str(opened['length'])+r',}[ \t]*',line):
            blocks.append({**opened,'end_line':idx,'closed':True,'content_lines':idx-opened['start_line']-1})
            opened=None
    if opened:
        blocks.append({**opened,'end_line':None,'closed':False,'content_lines':len(lines)-opened['start_line']})
    return {'blocks':blocks,'total_lines':len(lines)}

def line_extract(a):
    lines=_text(a,['text','ranges'])
    ranges=a['ranges']
    if not isinstance(ranges,list) or not 1<=len(ranges)<=20: raise ValueError('ranges')
    out=[]; prev=0
    for r in ranges:
        if not isinstance(r,list) or len(r)!=2 or any(type(i) not in (int,float) or not (-32001 <= i <= 32001) or int(i)!=i for i in r): raise ValueError('range')
        start,end=map(int,r)
        if not prev<start<=end<=len(lines): raise ValueError('range bounds or overlap')
        out.append({'start_line':start,'end_line':end,'text':'\n'.join(lines[start-1:end])})
        prev=end
    return {'ranges':out,'total_lines':len(lines)}
OPS={'doc.markdown_fence_inventory':fence_inventory,'text.line_extract':line_extract}
