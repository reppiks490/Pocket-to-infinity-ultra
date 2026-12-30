#!/usr/bin/env python3
"""One local interface for 248 reviewed static Pocket operations; no provider calls."""
import argparse,hashlib,json,os,pathlib,shutil,subprocess,sys,tempfile

ROOT=pathlib.Path(__file__).resolve().parents[1]
HERE=ROOT/'portable_unified'
GROUPS={
    'exchange':('portable_native/native_exchange.py',68,32768,4_000_000),
    'charts':('portable_charts/native_charts.mjs',8,32768,500000),
    'design':('portable_design/native_design.py',7,512000,4000000),
    'raster':('portable_raster/native_raster.py',5,240000,1400000),
    'pcm':('portable_pcm/native_pcm.py',2,200064,65536),
    'research_art':('portable_research_art/native_research_art.mjs',28,400000,4000000),
    'operations':('portable_operations/native_operations.mjs',23,400000,4000000),
    'tables':('portable_tables/native_table.mjs',6,400000,4000000),
    'text':('portable_text/native_text.py',7,400000,4000000),
    'config':('portable_config/native_config.py',5,400000,4000000),
    'planning':('portable_planning/native_planning.py',6,400000,4000000),
    'html':('portable_html/native_html.py',5,400000,4000000),
    'measure':('portable_measure/native_measure.py',6,400000,4000000),
    'image':('portable_image/native_image.py',6,240000,1400000),
    'signal':('signal_lab/portable.mjs',41,500_000,4_000_000),
    'math':('portable_math/native_math.mjs',25,400000,4000000),
}
MAX_LINE=516096
def encode(x):
    return json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf8')
def decode(raw):
    def unique(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate field')
            d[k]=v
        return d
    def invalid(_):raise ValueError('nonfinite')
    return json.loads(raw,object_pairs_hook=unique,parse_constant=invalid)
def load():
    pins=decode((HERE/'source_pins.json').read_bytes())
    if type(pins) is not dict or len(pins)!=194:raise ValueError('source pin count')
    for rel,digest in pins.items():
        path=pathlib.PurePosixPath(rel)
        if len(path.parts)<2 or path.parts[0] not in {'portable_native','portable_charts','portable_design','portable_raster','portable_pcm','portable_math','portable_research_art','portable_operations','portable_tables','portable_text','portable_config','portable_planning','portable_html','portable_measure','portable_image','signal_lab','portable_unified','offline'} or '..' in path.parts or path.is_absolute():raise ValueError('source pin path')
        target=ROOT/path
        if not target.resolve().is_relative_to(ROOT) or target.is_symlink() or hashlib.sha256(target.read_bytes()).hexdigest()!=digest:raise ValueError('source pin mismatch')
    groups=decode((HERE/'manifest.json').read_bytes())
    if set(groups)!=set(GROUPS):raise ValueError('group mismatch')
    names={};descriptors=[]
    for key,records in groups.items():
        if len(records)!=GROUPS[key][1]:raise ValueError('group count')
        for record in records:
            n=record['name']
            if n in names or type(n) is not str or type(record['inputSchema']) is not dict:raise ValueError('descriptor')
            names[n]=key;descriptors.append(record)
    return names,descriptors

def invoke(names,name,args):
    if type(name) is not str or name not in names or type(args) is not dict:raise ValueError('unknown or invalid local operation')
    path,_,limit,outlimit=GROUPS[names[name]]
    data=encode(args)
    if len(data)>limit:raise ValueError('input bounds')
    entry=ROOT/path
    if name=='lab.document':
        node=shutil.which('node')
        if not node:raise RuntimeError('Node runtime unavailable')
        cmd=[node,'--disable-proto=throw','--max-old-space-size=256',str(entry),'call',name]
        with tempfile.TemporaryDirectory(prefix='pocket-local-') as work:
            env={'PATH':os.defpath if not os.environ.get('PATH') else os.environ['PATH'],'HOME':work,'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TMPDIR':work}
            result=subprocess.run(cmd,input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=45,cwd=work,env=env,check=False)
        if result.returncode or len(result.stdout)>outlimit+1024:raise ValueError('operation refused or unavailable')
        specification=decode(result.stdout)
        if type(specification) is not dict:raise ValueError('invalid local document specification')
        return invoke(names,'html.report_create',specification)
    if path.endswith('.mjs'):
        node=shutil.which('node')
        if not node:raise RuntimeError('Node runtime unavailable')
        cmd=[node]+(['--disable-proto=throw','--max-old-space-size=256'] if names[name] in {'math','research_art','operations','tables','signal'} else [])+[str(entry),'call',name]
    else:cmd=[sys.executable,'-I','-B',str(entry),'call',name]
    with tempfile.TemporaryDirectory(prefix='pocket-local-') as work:
        env={'PATH':os.defpath if not os.environ.get('PATH') else os.environ['PATH'],'HOME':work,'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TMPDIR':work}
        result=subprocess.run(cmd,input=data,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=45,cwd=work,env=env,check=False)
    if result.returncode or len(result.stdout)>outlimit+1024:raise ValueError('operation refused or unavailable')
    value=decode(result.stdout)
    if type(value) is not dict:raise ValueError('invalid local result')
    return value

def error(i,code,message):return {'jsonrpc':'2.0','id':i,'error':{'code':code,'message':message}}
def reply(req,names,descriptors):
    if type(req) is not dict or req.get('jsonrpc')!='2.0' or type(req.get('method')) is not str:return error(None,-32600,'Invalid request')
    if 'id' not in req:return None
    i=req['id'];m=req['method'];p=req.get('params',{})
    if type(i) not in (str,int) or type(p) is not dict:return error(None,-32602,'Invalid params')
    try:
        if m=='initialize':
            version=p.get('protocolVersion')
            if version not in ('2024-11-05','2025-03-26','2025-06-18','2025-11-25'):version='2025-11-25'
            out={'protocolVersion':version,'capabilities':{'tools':{}},'serverInfo':{'name':'pocket-ultra-unified','version':'1.0.0'}}
        elif m=='ping':out={}
        elif m=='tools/list':out={'tools':descriptors}
        elif m=='tools/call':
            if set(p)-{'name','arguments'}:raise ValueError('unknown field')
            out={'content':[{'type':'text','text':encode(invoke(names,p.get('name'),p.get('arguments',{}))).decode()}],'isError':False}
        else:return error(i,-32601,'Unknown method')
        return {'jsonrpc':'2.0','id':i,'result':out}
    except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):return error(i,-32602,'Invalid, refused or unavailable local operation')
    except (RuntimeError,OSError,subprocess.SubprocessError):return error(i,-32001,'Required local runtime unavailable or timed out')

def serve(names,descriptors):
    while True:
        line=sys.stdin.buffer.readline(MAX_LINE+1)
        if not line:return
        if len(line)>MAX_LINE:
            print(encode(error(None,-32600,'Request exceeds limit')).decode(),flush=True);return
        try:out=reply(decode(line),names,descriptors)
        except (ValueError,TypeError,UnicodeError,RecursionError):out=error(None,-32700,'Invalid JSON')
        if out is not None:print(encode(out).decode(),flush=True)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('list','call','mcp'));parser.add_argument('name',nargs='?');a=parser.parse_args()
    try:
        names,desc=load()
        if a.mode=='list' and a.name is None:print(encode(desc).decode())
        elif a.mode=='mcp' and a.name is None:serve(names,desc)
        elif a.mode=='call' and a.name is not None:
            raw=sys.stdin.buffer.read(MAX_LINE+1)
            if len(raw)>MAX_LINE:raise ValueError('input bounds')
            print(encode(invoke(names,a.name,decode(raw))).decode())
        else:raise ValueError('invalid invocation')
    except (ValueError,TypeError,UnicodeError,RuntimeError,OSError,subprocess.SubprocessError,RecursionError):raise SystemExit('Local gateway refused or unavailable') from None
if __name__=='__main__':main()
