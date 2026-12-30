#!/usr/bin/env python3
"""Two fixed, local canonical PCM metrics; no audio synthesis or arbitrary files."""
import argparse,json,pathlib,sys
ROOT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from native_pcm_metrics import audit,compare
TOOLS=json.loads((ROOT/'manifest.json').read_text())
NAMES={x['name'] for x in TOOLS}
MAX_INPUT=200064
MAX_OUTPUT=65536
def encode(x):return json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
def decode(raw):
    def unique(items):
        out={}
        for k,v in items:
            if k in out:raise ValueError('duplicate field')
            out[k]=v
        return out
    def invalid(_):raise ValueError('invalid numeric field')
    return json.loads(raw,object_pairs_hook=unique,parse_constant=invalid)
def invoke(name,args):
    if type(name) is not str or name not in NAMES or type(args) is not dict or len(encode(args))>MAX_INPUT:raise ValueError('invalid input')
    result=(audit if name=='pocket_native_pcm_audit' else compare)(args)
    if len(encode(result))>MAX_OUTPUT:raise ValueError('output bound')
    return result
def reply(req):
    if type(req) is not dict or req.get('jsonrpc')!='2.0':return {'jsonrpc':'2.0','id':None,'error':{'code':-32600,'message':'Invalid request'}}
    if 'id' not in req:return None
    i=req['id'];m=req.get('method');p=req.get('params',{})
    try:
        if type(p) is not dict:raise ValueError('params')
        if m=='initialize':r={'protocolVersion':'2025-11-25','capabilities':{'tools':{}},'serverInfo':{'name':'pocket-ultra-native-pcm','version':'1.0.0'}}
        elif m=='ping':r={}
        elif m=='tools/list':r={'tools':TOOLS}
        elif m=='tools/call':
            if set(p)-{'name','arguments'}:raise ValueError('extra request field')
            r={'content':[{'type':'text','text':encode(invoke(p.get('name'),p.get('arguments'))).decode()}],'isError':False}
        else:return {'jsonrpc':'2.0','id':i,'error':{'code':-32601,'message':'Unknown method'}}
        return {'jsonrpc':'2.0','id':i,'result':r}
    except Exception:return {'jsonrpc':'2.0','id':i,'error':{'code':-32602,'message':'Invalid, unavailable, or unsupported local PCM input'}}
def serve():
    while True:
        raw=sys.stdin.buffer.readline(MAX_INPUT+4097)
        if not raw:return
        if len(raw)>MAX_INPUT+4096:
            print(encode({'jsonrpc':'2.0','id':None,'error':{'code':-32600,'message':'Request exceeds limit'}}).decode(),flush=True);return
        try:r=reply(decode(raw))
        except Exception:r={'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Invalid JSON'}}
        if r is not None:print(encode(r).decode(),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['list','call','mcp']);p.add_argument('name',nargs='?');a=p.parse_args()
    if a.mode=='list' and a.name is None:print(encode(TOOLS).decode());return
    if a.mode=='mcp' and a.name is None:serve();return
    try:
        if a.mode!='call':raise ValueError('mode')
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:raise ValueError('bounds')
        print(encode(invoke(a.name,decode(raw))).decode())
    except Exception:raise SystemExit('Invalid, unavailable, or unsupported local PCM input') from None
if __name__=='__main__':main()
