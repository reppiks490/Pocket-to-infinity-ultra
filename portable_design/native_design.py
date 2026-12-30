#!/usr/bin/env python3
"""Fixed offline document and design methods from reviewed Pocket W82 source."""
import base64, hashlib, json, sys, argparse, struct, xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
TOOLS=json.loads((ROOT/'manifest.json').read_text())
NAMES={r['name'] for r in TOOLS}
MAX_INPUT=512000
MAX_OUTPUT=4000000
def encode(value):
    return json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
def decode(raw):
    def pairs(items):
        out={}
        for k,v in items:
            if k in out:raise ValueError('duplicate field')
            out[k]=v
        return out
    def invalid(_):raise ValueError('non-finite number')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)
def artifact(raw,mime,engine):
    if not 0<len(raw)<=1000000:raise ValueError('artifact bounds')
    return {'engine':engine,'mime':mime,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'data_base64':base64.b64encode(raw).decode('ascii')}
def check_png(blob,w,h):
    if not 24<=len(blob)<=2000000 or blob[:8]!=b'\x89PNG\r\n\x1a\n' or blob[12:16]!=b'IHDR' or struct.unpack('>II',blob[16:24])!=(w,h):raise ValueError('PNG invalid')
def check_svg(raw):
    if len(raw)>150000 or b'<!DOCTYPE' in raw or b'<!ENTITY' in raw:raise ValueError('SVG bounds')
    root=ET.fromstring(raw)
    ns='{http://www.w3.org/2000/svg}'
    if root.tag!=ns+'svg':raise ValueError('SVG root')
    for e in root.iter():
        if e.tag not in {ns+x for x in ('svg','title','rect','text','path')}:raise ValueError('SVG element')
        if any(k.lower().startswith('on') or 'href' in k.lower() or 'url(' in v.lower() for k,v in e.attrib.items()):raise ValueError('SVG attribute')
    return int(root.attrib['width']),int(root.attrib['height'])
def invoke(name,args):
    if name not in NAMES or type(args) is not dict or len(encode(args))>MAX_INPUT:raise ValueError('unregistered or oversized input')
    if name=='pocket_native_palette':
        from native_palette import render
        out=render(args)
        svg=base64.b64decode(out['svg'],validate=True);png=base64.b64decode(out['png'],validate=True)
        w,h=check_svg(svg);check_png(png,w,h)
        if hashlib.sha256(svg).hexdigest()!=out['svg_sha256'] or hashlib.sha256(png).hexdigest()!=out['png_sha256']:raise ValueError('digest')
    elif name=='pocket_native_schedule':
        from native_schedule_svg import schedule_svg,render_schedule
        if not {'tasks','days'}<=set(args)<={'tasks','days','render_png'} or type(args.get('render_png',False)) is not bool:raise ValueError('fields')
        if args.get('render_png',False):out=render_schedule(args['tasks'],args['days'])
        else:
            svg=schedule_svg(args['tasks'],args['days'])
            out={'engine':'deterministic SVG','mime':'image/svg+xml','sha256':hashlib.sha256(svg.encode()).hexdigest(),'svg':svg}
        w,h=check_svg(out['svg'].encode())
        if args.get('render_png',False):
            png=base64.b64decode(out['png_base64'],validate=True);check_png(png,w,h)
    elif name=='pocket_native_docx':
        from native_docx import report
        out=artifact(report(args),'application/vnd.openxmlformats-officedocument.wordprocessingml.document','python-docx')
    elif name=='pocket_native_pdf':
        from native_pdf import report_pdf
        out=artifact(report_pdf(args),'application/pdf','ReportLab')
    elif name=='pocket_native_workbook':
        from native_workbook import workbook,workbook_sheets
        if set(args)=={'rows'}:raw=workbook(args['rows'])
        elif set(args)=={'sheets'}:raw=workbook_sheets(args['sheets'])
        else:raise ValueError('fields')
        out=artifact(raw,'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet','XlsxWriter')
    elif name=='pocket_native_workbook_chart':
        from native_table_charts import workbook_chart
        out=workbook_chart(args)
    elif name=='pocket_native_docx_table':
        from native_table_charts import docx_table
        out=docx_table(args)
    else:raise ValueError('unregistered')
    if len(encode(out))>MAX_OUTPUT:raise ValueError('output bounds')
    return out
def reply(req):
    if type(req) is not dict or req.get('jsonrpc')!='2.0':return {'jsonrpc':'2.0','id':None,'error':{'code':-32600,'message':'Invalid request'}}
    if 'id' not in req:return None
    i=req['id'];method=req.get('method');params=req.get('params',{})
    try:
        if type(params) is not dict:raise ValueError('params')
        if method=='initialize':result={'protocolVersion':'2025-11-25','capabilities':{'tools':{}},'serverInfo':{'name':'pocket-ultra-native-design','version':'1.0.0'}}
        elif method=='ping':result={}
        elif method=='tools/list':result={'tools':TOOLS}
        elif method=='tools/call':result={'content':[{'type':'text','text':encode(invoke(params.get('name'),params.get('arguments'))).decode()}],'isError':False}
        else:return {'jsonrpc':'2.0','id':i,'error':{'code':-32601,'message':'Unknown method'}}
    except ImportError:return {'jsonrpc':'2.0','id':i,'error':{'code':-32001,'message':'Required local dependency unavailable'}}
    except Exception:return {'jsonrpc':'2.0','id':i,'error':{'code':-32602,'message':'Invalid, unavailable, or unsupported local artifact input'}}
    return {'jsonrpc':'2.0','id':i,'result':result}
def serve():
    while True:
        data=sys.stdin.buffer.readline(MAX_INPUT+4097)
        if not data:return
        if len(data)>MAX_INPUT+4096:
            print('{"jsonrpc":"2.0","id":null,"error":{"code":-32600,"message":"Request exceeds limit"}}',flush=True);return
        try:out=reply(decode(data))
        except Exception:out={'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Invalid JSON'}}
        if out is not None:print(encode(out).decode(),flush=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['list','call','mcp']);p.add_argument('name',nargs='?');a=p.parse_args()
    if a.mode=='list':print(encode(TOOLS).decode());return
    if a.mode=='mcp':serve();return
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:raise ValueError('input bound')
        print(encode(invoke(a.name,decode(raw))).decode())
    except Exception:raise SystemExit('Invalid, unavailable, or unsupported local artifact input') from None
if __name__=='__main__':main()
