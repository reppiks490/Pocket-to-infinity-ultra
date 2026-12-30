#!/usr/bin/env python3
"""Separate public metadata MCP/CLI. The existing local gateway remains offline."""
import hashlib,json,pathlib,sys
HERE=pathlib.Path(__file__).resolve().parent
MAX_INPUT=16000
MAX_OUTPUT=100000
ALLOWED=('culture.prize_year_metadata','culture.met_object_metadata','culture.met_departments','culture.met_title_ids')
def enc(v):return json.dumps(v,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf8')
def emit(v):
    raw=enc(v)
    if len(raw)>MAX_OUTPUT:raise ValueError('output too large')
    sys.stdout.buffer.write(raw+b'\n');sys.stdout.buffer.flush()
def error(i,code,msg):return {'jsonrpc':'2.0','id':i,'error':{'code':code,'message':msg}}
def main():
    pins=json.loads((HERE/'source_pins.json').read_text())
    if set(pins)!={'manifest.json','public_metadata.py'}:raise ValueError('source inventory mismatch')
    for n,h in pins.items():
        p=HERE/n
        if p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError('source mismatch')
    sys.path.insert(0,str(HERE))
    from public_metadata import Reader,strict_json,url_for
    manifest=strict_json((HERE/'manifest.json').read_bytes())
    if tuple(d['name'] for d in manifest)!=ALLOWED:raise ValueError('inventory mismatch')
    reader=Reader()
    def invoke(n,a):
        if type(n) is not str or n not in ALLOWED or type(a) is not dict:raise ValueError('unknown operation')
        return reader.read(n,a)
    if sys.argv[1:]==['list']:emit(manifest);return
    if len(sys.argv)==3 and sys.argv[1]=='call':
        data=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(data)>MAX_INPUT:raise ValueError('input too large')
        emit(invoke(sys.argv[2],strict_json(data)));return
    if sys.argv[1:]!=['mcp']:raise ValueError('unknown mode')
    ready=False; initialized=False
    while True:
        raw=sys.stdin.buffer.readline(MAX_INPUT+1)
        if not raw:break
        if len(raw)>MAX_INPUT:
            # Oversized request terminates this session without processing a tail.
            emit(error(None,-32600,'Input limit'));break
        try:req=strict_json(raw)
        except (ValueError,TypeError,UnicodeError,RecursionError):emit(error(None,-32700,'Invalid JSON'));continue
        if type(req) is not dict or req.get('jsonrpc')!='2.0' or type(req.get('method')) is not str:
            emit(error(None,-32600,'Invalid request'));continue
        meth=req['method'];p=req.get('params',{});i=req.get('id')
        if 'id' not in req:
            if meth=='notifications/initialized' and initialized:ready=True
            continue
        if type(i) not in (int,str) or type(p) is not dict:emit(error(None,-32602,'Invalid params'));continue
        try:
            if meth=='initialize' and not initialized:
                if type(p.get('clientInfo')) is not dict or type(p.get('capabilities')) is not dict or type(p.get('protocolVersion')) is not str:raise ValueError('invalid init')
                ver=p['protocolVersion'] if p['protocolVersion'] in ('2025-11-25','2025-06-18') else '2025-11-25';initialized=True
                result={'protocolVersion':ver,'capabilities':{'tools':{'listChanged':False}},'serverInfo':{'name':'pocket-public-metadata','version':'1.0.0'}}
            elif meth=='ping':result={}
            elif meth=='tools/list' and ready and not p:result={'tools':manifest}
            elif meth=='tools/call' and ready and set(p)=={'name','arguments'}:
                value=invoke(p['name'],p['arguments']);result={'content':[{'type':'text','text':enc(value).decode('utf8')}]}
            else:emit(error(i,-32601,'Unsupported or uninitialized method'));continue
            emit({'jsonrpc':'2.0','id':i,'result':result})
        except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError,OSError):emit(error(i,-32602,'Operation refused or unavailable; no retry'))
if __name__=='__main__':
    try:main()
    except (ValueError,TypeError,KeyError,UnicodeError,RecursionError,OverflowError,OSError):
        print('Bounded public metadata operation refused or unavailable; no retry',file=sys.stderr);raise SystemExit(2) from None
