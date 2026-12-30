#!/usr/bin/env python3
"""Five bounded offline vector/raster and PNG inspection operations."""
import argparse,json,sys,hashlib,base64,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from design_artifacts import schema
TOOLS=json.loads((ROOT/'manifest_base.json').read_text())+[
 {'name':'pocket_native_chart','description':'Render a fixed local line, area, bar or scatter chart.','inputSchema':schema('design.chart')},
 {'name':'pocket_native_drawing','description':'Render bounded normalized strokes as local SVG and PNG.','inputSchema':schema('design.drawing')}]
NAMES={x['name'] for x in TOOLS}
MAX_INPUT=240000
MAX_OUTPUT=1400000
def encode(v):return json.dumps(v,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
def decode(raw):
    def unique(items):
        o={}
        for k,v in items:
            if k in o:raise ValueError('duplicate input')
            o[k]=v
        return o
    def invalid(_):raise ValueError('nonfinite')
    return json.loads(raw,object_pairs_hook=unique,parse_constant=invalid)
def invoke(n,a):
    if n not in NAMES or type(a) is not dict or len(encode(a))>MAX_INPUT:raise ValueError('request')
    if n=='pocket_native_heatmap':
        from native_heatmap import render_heatmap
        out=render_heatmap(a)
    elif n in ('pocket_native_chart','pocket_native_drawing'):
        from native_vector import render_vector
        out=render_vector('chart' if n=='pocket_native_chart' else 'drawing',a)
    elif n in ('pocket_native_png_audit','pocket_native_png_compare'):
        from native_pixels import audit,compare
        out=(audit if n=='pocket_native_png_audit' else compare)(a)
    else:raise ValueError('unknown')
    if 'png_base64' in out:
        svg=base64.b64decode(out['svg_base64'],validate=True)
        png=base64.b64decode(out['png_base64'],validate=True)
        if hashlib.sha256(svg).hexdigest()!=out['svg_sha256'] or hashlib.sha256(png).hexdigest()!=out['png_sha256']:raise ValueError('digest')
        if png[:8]!=b'\x89PNG\r\n\x1a\n' or struct.unpack('>II',png[16:24])!=(out['width'],out['height']):raise ValueError('dimensions')
    if len(encode(out))>MAX_OUTPUT:raise ValueError('output bound')
    return out
def reply(req):
    if type(req) is not dict or req.get('jsonrpc')!='2.0':return {'jsonrpc':'2.0','id':None,'error':{'code':-32600,'message':'Invalid request'}}
    if 'id' not in req:return None
    i=req['id'];m=req.get('method');p=req.get('params',{})
    try:
        if type(p) is not dict:raise ValueError('params')
        if m=='initialize':r={'protocolVersion':'2025-11-25','capabilities':{'tools':{}},'serverInfo':{'name':'pocket-ultra-native-raster','version':'1.0.0'}}
        elif m=='ping':r={}
        elif m=='tools/list':r={'tools':TOOLS}
        elif m=='tools/call':r={'content':[{'type':'text','text':encode(invoke(p.get('name'),p.get('arguments'))).decode()}],'isError':False}
        else:return {'jsonrpc':'2.0','id':i,'error':{'code':-32601,'message':'Unknown method'}}
    except ImportError:return {'jsonrpc':'2.0','id':i,'error':{'code':-32001,'message':'Required local dependency unavailable'}}
    except Exception:return {'jsonrpc':'2.0','id':i,'error':{'code':-32602,'message':'Invalid, unavailable or unsupported local raster input'}}
    return {'jsonrpc':'2.0','id':i,'result':r}
def serve():
    while True:
        raw=sys.stdin.buffer.readline(MAX_INPUT+4097)
        if not raw:return
        if len(raw)>MAX_INPUT+4096:
            print('{"jsonrpc":"2.0","id":null,"error":{"code":-32600,"message":"Request exceeds limit"}}',flush=True);return
        try:r=reply(decode(raw))
        except Exception:r={'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Invalid JSON'}}
        if r is not None:print(encode(r).decode(),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['list','call','mcp']);p.add_argument('name',nargs='?');a=p.parse_args()
    if a.mode=='list':print(encode(TOOLS).decode());return
    if a.mode=='mcp':serve();return
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:raise ValueError('bounds')
        print(encode(invoke(a.name,decode(raw))).decode())
    except Exception:raise SystemExit('Invalid, unavailable or unsupported local raster input') from None
if __name__=='__main__':main()
