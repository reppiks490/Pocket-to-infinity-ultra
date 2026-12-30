"""Static restricted HTML document processing, never executes or fetches markup."""
import hashlib
import html
from html.parser import HTMLParser
from dataclasses import dataclass,field
import re

VOID={'br','hr','img','meta'}
HEADINGS={f'h{i}' for i in range(1,7)}
TAGS={'html','head','title','body','main','header','footer','nav','aside','article','section','div','span','p','ul','ol','li','blockquote','pre','code','strong','em','b','i','small','a','table','caption','thead','tbody','tfoot','tr','th','td',*VOID,*HEADINGS}
ATTRS={'id','class','title','lang','role','aria-label','alt','src','href','scope','colspan','rowspan','charset','name','content'}
def require(ok):
    if not ok:raise ValueError('unsupported bounded static HTML')
def fields(x,required,optional=()):
    require(type(x) is dict and set(required)<=set(x)<=set(required)|set(optional))
def string(x,n=100000):
    require(type(x) is str and len(x)<=n and len(x.encode('utf8'))<=n*4 and '\0' not in x)
    return x
def sha(x):return hashlib.sha256(x.encode('utf8')).hexdigest()
def norm(x):return ' '.join(x.split())
@dataclass
class Node:
    tag:str
    attrs:dict
    line:int
    items:list=field(default_factory=list)
class Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root=Node('#root',{},1);self.stack=[self.root];self.count=0;self.decl=False
    def handle_decl(self,d):
        require(not self.decl and not self.root.items and norm(d).lower()=='doctype html');self.decl=True
    def unknown_decl(self,d):raise ValueError('unsupported declaration')
    def handle_pi(self,d):raise ValueError('unsupported instruction')
    def handle_starttag(self,t,attrs):
        require(t in TAGS and self.count<3000 and len(self.stack)<=32 and len(attrs)<=20)
        a={}
        for k,v in attrs:
            require(k in ATTRS and k not in a and v is not None);a[k]=string(v,1000)
        n=Node(t,a,self.getpos()[0]);self.stack[-1].items.append(n);self.count+=1
        if t not in VOID:self.stack.append(n)
    def handle_startendtag(self,t,attrs):
        require(t in VOID);self.handle_starttag(t,attrs)
    def handle_endtag(self,t):
        require(len(self.stack)>1 and t==self.stack[-1].tag);self.stack.pop()
    def handle_data(self,d):
        require(len(d)<=100000)
        # Keep only literal decoded text; no embedded URL is read or resolved.
        self.stack[-1].items.append(d)
def parse(s):
    string(s);p=Parser();p.feed(s);p.close();require(len(p.stack)==1)
    return p.root
def children(n):return [x for x in n.items if isinstance(x,Node)]
def nodes(n):
    for c in children(n):
        yield c;yield from nodes(c)
def text(n):
    return ''.join(x if isinstance(x,str) else ' ' if x.tag=='br' else text(x) for x in n.items)
def data(a):
    fields(a,('html',));s=string(a['html']);return s,parse(s)
def outlines(a):
    s,root=data(a);headings=[];stack=[]
    for n in nodes(root):
        if n.tag in HEADINGS:
            level=int(n.tag[1])
            while stack and stack[-1]['level']>=level:stack.pop()
            row={'level':level,'text':norm(text(n)),'line':n.line,'parent_index':stack[-1]['index'] if stack else None,'index':len(headings)}
            headings.append(row);stack.append(row)
    require(len(headings)<=300)
    return {'source_sha256':sha(s),'headings':headings,'scope':'Explicit heading tags and decoded whitespace-normalized text; not a rendered DOM'}
def blocks(a):
    s,root=data(a);out=[];types={'p','li','pre','blockquote'}
    for n in nodes(root):
        if n.tag in types and not any(v.tag in types for v in nodes(n)):
            value=text(n) if n.tag=='pre' else norm(text(n))
            out.append({'tag':n.tag,'line':n.line,'text':value})
    require(len(out)<=1000)
    return {'source_sha256':sha(s),'blocks':out,'scope':'Leaf paragraph/list/quote/pre blocks only; not visible browser text or arbitrary page content'}
def nonblank(n):return any(isinstance(x,str) and norm(x) for x in n.items)
def extract_tables(a):
    s,root=data(a);result=[]
    for n in nodes(root):
        if n.tag!='table':continue
        require(len(result)<20 and not nonblank(n))
        caps=[];rows=[]
        for k in children(n):
            if k.tag=='caption':caps.append(norm(text(k)));require(not any(x.tag=='table' for x in nodes(k)))
            elif k.tag in {'thead','tbody','tfoot'}:
                require(not nonblank(k) and all(x.tag=='tr' for x in children(k)));rows.extend((x,k.tag) for x in children(k))
            elif k.tag=='tr':rows.append((k,'direct'))
            else:raise ValueError('not a simple table')
        require(len(caps)<=1 and 1<=len(rows)<=500)
        values=[];kinds=[];groups=[];width=None
        for row,group in rows:
            require(not nonblank(row));cells=children(row);require(1<=len(cells)<=40 and all(c.tag in {'td','th'} for c in cells))
            if width is None:width=len(cells)
            require(len(cells)==width)
            vals=[];tags=[]
            for c in cells:
                require(c.attrs.get('rowspan','1')=='1' and c.attrs.get('colspan','1')=='1')
                require(not any(x.tag not in {'span','br','strong','em','b','i','small','code','a'} for x in nodes(c)))
                v=norm(text(c));require(len(v)<=4000);vals.append(v);tags.append(c.tag)
            values.append(vals);kinds.append(tags);groups.append(group)
        header=values[0] if all(x=='th' for x in kinds[0]) else None
        result.append({'line':n.line,'caption':caps[0] if caps else None,'width':width,'header':header,'rows':values[1:] if header is not None else values,'all_rows':values,'cell_tags':kinds,'row_groups':groups})
    return {'source_sha256':sha(s),'tables':result,'scope':'Explicit rectangular tables only; no browser repair, merged cells, nested tables or type inference'}
def metadata(a):
    s,root=data(a);ns=list(nodes(root))
    titles=[norm(text(n)) for n in ns if n.tag=='title']
    langs=[n.attrs.get('lang') for n in ns if n.tag=='html']
    images=[];levels=[];landmarks={}
    for n in ns:
        if n.tag=='img':
            alt=n.attrs.get('alt');images.append({'line':n.line,'alt_status':'missing' if alt is None else 'empty' if not norm(alt) else 'present'})
        if n.tag in HEADINGS:levels.append(int(n.tag[1]))
        if n.tag in {'main','nav','header','footer','aside','article'}:landmarks[n.tag]=landmarks.get(n.tag,0)+1
    gaps=[{'index':i,'from':a0,'to':b0} for i,(a0,b0) in enumerate(zip(levels,levels[1:]),1) if b0>a0+1]
    return {'source_sha256':sha(s),'title_values':titles,'html_lang_values':langs,'heading_levels':levels,'heading_gaps':gaps,'h1_count':levels.count(1),'explicit_landmark_counts':landmarks,'images':images,'scope':'Limited source markup signals only; no accessibility, validity, contrast or browser conformance certification'}
def report(a):
    fields(a,('title','sections'),('subtitle',))
    title=string(a['title'],300);require(bool(norm(title)))
    subtitle=string(a.get('subtitle',''),1000)
    sections=a['sections'];require(type(sections) is list and 1<=len(sections)<=40)
    esc=lambda t:html.escape(t,quote=True)
    out=['<!doctype html><html lang="en"><head><meta charset="utf-8"><title>',esc(title),'</title></head><body><main><header><h1>',esc(title),'</h1>']
    if subtitle:out.extend(['<p>',esc(subtitle),'</p>'])
    out.append('</header>')
    total_rows=0
    for sec in sections:
        fields(sec,('heading','paragraphs','bullets'),('table',))
        h=string(sec['heading'],300);require(bool(norm(h)))
        pars=sec['paragraphs'];bullets=sec['bullets']
        require(type(pars) is list and len(pars)<=30 and type(bullets) is list and len(bullets)<=30)
        out.extend(['<section><h2>',esc(h),'</h2>'])
        for v in pars:out.extend(['<p>',esc(string(v,4000)),'</p>'])
        if bullets:
            out.append('<ul>')
            for v in bullets:out.extend(['<li>',esc(string(v,1000)),'</li>'])
            out.append('</ul>')
        if 'table' in sec:
            t=sec['table'];fields(t,('caption','headers','rows'));c=string(t['caption'],300)
            hs=t['headers'];rs=t['rows'];require(type(hs) is list and 1<=len(hs)<=40 and type(rs) is list and len(rs)<=200 and all(bool(norm(string(v,1000))) for v in hs))
            total_rows+=len(rs);require(total_rows<=500)
            out.extend(['<table><caption>',esc(c),'</caption><thead><tr>'])
            for v in hs:out.extend(['<th scope="col">',esc(v),'</th>'])
            out.append('</tr></thead><tbody>')
            for r in rs:
                require(type(r) is list and len(r)==len(hs));out.append('<tr>')
                for v in r:out.extend(['<td>',esc(string(v,4000)),'</td>'])
                out.append('</tr>')
            out.append('</tbody></table>')
        out.append('</section>')
    out.append('</main></body></html>')
    value=''.join(out);require(len(value)<=100000)
    # Independent parser structural admission: same bounded subset.
    parse(value)
    return {'html':value,'sha256':sha(value),'bytes':len(value.encode('utf8')),'section_count':len(sections),'table_body_row_count':total_rows,'scope':'Inert semantic HTML report from literal supplied fields; no scripts, external URLs or filesystem writes'}
OPERATIONS={'html.outline':outlines,'html.text_blocks':blocks,'html.extract_tables':extract_tables,'html.document_metadata':metadata,'html.report_create':report}
