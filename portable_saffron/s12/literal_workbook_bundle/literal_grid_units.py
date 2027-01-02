"""Measure bounded literal text data in UTF-16 units; preserve source text."""
import json,re,sys,hashlib
MAX_UNITS=1000000
MAX_JSON=6200000
def parse(s):
    if len(s)>MAX_JSON:raise ValueError('input text size')
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate key')
            d[k]=v
        return d
    return json.loads(s,object_pairs_hook=pairs)
def units(s):
    if type(s) is not str or len(s)>4096:raise ValueError('cell text bounds')
    if any(not (ord(c) in (9,10,13) or 32<=ord(c)<=0xd7ff or 0xe000<=ord(c)<=0xfffd or 0x10000<=ord(c)<=0x10ffff) for c in s) or re.search(r'_x[0-9a-fA-F]{4}_',s):raise ValueError('unsupported literal text')
    u=len(s.encode('utf-16-le'))//2
    if u>4096:raise ValueError('UTF16 cell budget')
    return u
def measure(d):
    if type(d) is not dict or set(d)!={'header','rows'}:raise ValueError('schema')
    h,rows=d['header'],d['rows']
    if type(h) is not list or not 1<=len(h)<=32 or type(rows) is not list or not 1<=len(rows)<=512:raise ValueError('grid bounds')
    costs=[];total=0;maxcell=0
    for row in [h]+rows:
        if type(row) is not list or len(row)!=len(h):raise ValueError('grid width')
        v=[units(s) for s in row];u=sum(v);total+=u
        if total>MAX_UNITS:raise ValueError('total source text budget')
        costs.append(u);maxcell=max(maxcell,*v)
    raw=json.dumps(d,ensure_ascii=False,separators=(',',':'),sort_keys=True).encode('utf8')
    return dict(columns=len(h),header_units=costs[0],row_units=costs[1:],total_source_units=total,max_cell_units=maxcell,source_sha256=hashlib.sha256(raw).hexdigest(),scope='Literal UTF-16 code units, including CR/LF separately. No Unicode normalization, no cell edits, no formula evaluation. Header once for source budget; partition planner counts repeated headers.')
if __name__=='__main__':
    try:print(json.dumps(measure(parse(sys.stdin.read(MAX_JSON+1))),sort_keys=True,indent=2))
    except (ValueError,TypeError,RecursionError) as e:print(str(e),file=sys.stderr);raise SystemExit(2)
