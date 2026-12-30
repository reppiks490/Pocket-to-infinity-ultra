"""Bounded data-only text and Markdown methods. No external reads or execution."""
import collections,difflib,hashlib,re,string
MAX_TEXT=100_000
MAX_PARAGRAPHS=500
MAX_CELL=400
MAX_ROWS=200
MAX_COLS=20

def need(ok,message):
    if not ok:raise ValueError(message)
def fields(a,required):
    need(type(a) is dict and set(a)==set(required),'Expected exact fields')
def text(v,maxlen=MAX_TEXT,minlen=0):
    need(type(v) is str and minlen<=len(v)<=maxlen,'Text bounds')
    v.encode('utf8','strict')
    return v
def integer(v,lo,hi):
    need(type(v) is int and lo<=v<=hi,'Integer bounds');return v
def hash_text(s):return hashlib.sha256(s.encode('utf8')).hexdigest()
def span(s,start,end):
    return {'start':start,'end':end,'text':s[start:end]}
def paragraphs(s):
    result=[];start=None;first=0;end=0;last=0
    for ln,m in enumerate(re.finditer(r'[^\n]*\n|[^\n]+$',s),1):
        line=m.group()
        if not line.strip(' \t\r\n'):
            if start is not None:
                result.append(dict(span(s,start,end),line_start=first,line_end=last));start=None
            continue
        if start is None:start=m.start();first=ln
        # Omit only the terminating LF/CRLF of the final nonblank line.
        end=m.end()-(2 if line.endswith('\r\n') else 1 if line.endswith('\n') else 0);last=ln
    if start is not None:result.append(dict(span(s,start,end),line_start=first,line_end=last))
    need(len(result)<=MAX_PARAGRAPHS,'Too many paragraphs')
    return result
def para(a):
    fields(a,('text',));s=text(a['text'])
    return {'source_sha256':hash_text(s),'offset_unit':'unicode_codepoint','paragraphs':paragraphs(s)}
def chunks(a):
    fields(a,('text','max_chars'));s=text(a['text']);n=integer(a['max_chars'],32,10000)
    result=[];start=0
    while start<len(s):
        end=min(start+n,len(s))
        if end<len(s):
            # Prefer a nearby natural boundary without normalizing or losing any bytes.
            for pos in range(end-1,start+n//2-1,-1):
                if s[pos].isspace():end=pos+1;break
        result.append(span(s,start,end));start=end
        need(len(result)<=1000,'Too many chunks; raise max_chars')
    return {'source_sha256':hash_text(s),'offset_unit':'unicode_codepoint','chunks':result}
def quotes(a):
    fields(a,('text','quotes'));s=text(a['text']);qs=a['quotes']
    need(type(qs) is list and 1<=len(qs)<=50,'Quote count')
    result=[];ids=set()
    for q in qs:
        fields(q,('id','quote','start'));label=text(q['id'],80,1);needle=text(q['quote'],2000,1)
        need(label not in ids and label.strip()==label and needle.strip(),'Duplicate ID or blank quote');ids.add(label)
        supplied=q['start'];need(supplied is None or type(supplied) is int and 0<=supplied<=len(s),'Invalid supplied offset')
        found=[];pos=0
        while len(found)<101:
            i=s.find(needle,pos)
            if i<0:break
            found.append(i);pos=i+1
        lower=len(found)>100;positions=found[:100];picked=None
        if supplied is not None:
            if s.startswith(needle,supplied):status='EXACT_AT_OFFSET';picked=supplied
            else:status='OFFSET_MISMATCH'
        elif not found:status='NOT_FOUND'
        elif len(found)==1:status='UNIQUE_EXACT';picked=found[0]
        else:status='AMBIGUOUS'
        result.append({'id':label,'status':status,'start':picked,'end':None if picked is None else picked+len(needle),
                       'match_count':len(found),'match_count_is_lower_bound':lower,'positions':positions,'quote_sha256':hash_text(needle)})
    return {'source_sha256':hash_text(s),'offset_unit':'unicode_codepoint','quotes':result}
TOKEN=re.compile(r"[^\W_]+(?:['’][^\W_]+)?",re.UNICODE)
def tokens(s):return [m.group().casefold() for m in TOKEN.finditer(s)]
def rank(a):
    fields(a,('text','query','limit'));s=text(a['text']);q=text(a['query'],500,1);limit=integer(a['limit'],1,20)
    terms=list(dict.fromkeys(tokens(q)));need(1<=len(terms)<=32,'Query must contain 1–32 distinct words')
    candidates=[]
    for p in paragraphs(s):
        counts=collections.Counter(tokens(p['text']))
        matched=[t for t in terms if counts[t]]
        if matched:
            hits=sum(min(3,counts[t]) for t in matched)
            candidates.append(dict(p,matched_terms=matched,coverage=len(matched)/len(terms),capped_hits=hits))
    candidates.sort(key=lambda x:(-x['coverage'],-x['capped_hits'],x['start']))
    return {'source_sha256':hash_text(s),'offset_unit':'unicode_codepoint','query_terms':terms,'matches':candidates[:limit],
            'total_matching_paragraphs':len(candidates),'scope':'LEXICAL_RELEVANCE_NOT_FACTUAL_VERIFICATION'}
def diff(a):
    fields(a,('old','new'));old=text(a['old']);new=text(a['new'])
    x=old.splitlines(keepends=True);y=new.splitlines(keepends=True)
    need(len(x)<=500 and len(y)<=500,'Line count bound')
    changes=[];counts={'equal':0,'deleted':0,'inserted':0}
    for tag,i,j,k,l in difflib.SequenceMatcher(None,x,y,autojunk=False).get_opcodes():
        changes.append({'op':tag,'old_start':i,'old_end':j,'new_start':k,'new_end':l,'old_lines':x[i:j],'new_lines':y[k:l]})
        if tag=='equal':counts['equal']+=j-i
        else:counts['deleted']+=j-i;counts['inserted']+=l-k
    return {'old_sha256':hash_text(old),'new_sha256':hash_text(new),'old_line_count':len(x),'new_line_count':len(y),
            'counts':counts,'changes':changes,'line_index_base':0}
def cell(s):
    text(s,MAX_CELL)
    need(s==s.strip() and all(ord(c)>=32 and ord(c)!=127 for c in s),'Cells must be single-line literal trimmed text')
    return s
def split_row(line):
    need(line.startswith('|') and line.endswith('|'),'Use explicit beginning and ending pipes')
    out=[];buf=[];i=1
    while i<len(line):
        ch=line[i];i+=1
        if ch=='\\':
            need(i<len(line) and line[i] in string.punctuation,'Invalid table escape')
            buf.append(line[i]);i+=1
        elif ch=='|':
            out.append(cell(''.join(buf).strip()));buf=[]
        else:buf.append(ch)
    need(not buf and 1<=len(out)<=MAX_COLS,'Invalid row terminator or width')
    return out
def alignment(s):
    need(re.fullmatch(r':?-{3,}:?',s) is not None,'Invalid alignment marker')
    return 'center' if s.startswith(':') and s.endswith(':') else 'left' if s.startswith(':') else 'right' if s.endswith(':') else 'none'
def md_parse(a):
    fields(a,('markdown',));s=text(a['markdown'],100000,1)
    lines=s.splitlines()
    need(2<=len(lines)<=MAX_ROWS+2 and all(x and x==x.strip() for x in lines),'One contiguous Markdown table required')
    rows=[split_row(x) for x in lines]
    width=len(rows[0]);need(all(len(r)==width for r in rows),'Ragged Markdown table')
    need(all(rows[0]) and len(set(rows[0]))==width,'Distinct nonblank headers required')
    return {'headers':rows[0],'alignments':[alignment(x) for x in rows[1]],'rows':rows[2:]}
def md_render(a):
    fields(a,('headers','alignments','rows'));head=a['headers'];align=a['alignments'];rows=a['rows']
    need(type(head) is list and 1<=len(head)<=MAX_COLS and all(cell(s) for s in head) and len(set(head))==len(head),'Distinct nonblank headers required')
    marks={'none':'---','left':':---','right':'---:','center':':---:'}
    need(type(align) is list and len(align)==len(head) and all(type(x) is str and x in marks for x in align),'Alignment width or value')
    need(type(rows) is list and len(rows)<=MAX_ROWS and all(type(r) is list and len(r)==len(head) for r in rows),'Ragged or oversized table')
    def literal(v):
        return ''.join('\\'+c if c in string.punctuation else c for c in cell(v))
    def line(r):return '| '+' | '.join(literal(v) for v in r)+' |'
    output='\n'.join([line(head),'| '+' | '.join(marks[x] for x in align)+' |',*[line(r) for r in rows]])+'\n'
    need(len(output)<=100000,'Rendered table too large')
    return {'markdown':output,'sha256':hash_text(output),'row_count':len(rows),'columns':len(head)}

OPERATIONS={'text.paragraph_spans':para,'text.segment_chunks':chunks,'text.verify_quotes':quotes,
            'text.rank_evidence':rank,'text.diff_lines':diff,'doc.markdown_table_parse':md_parse,'doc.markdown_table_render':md_render}
