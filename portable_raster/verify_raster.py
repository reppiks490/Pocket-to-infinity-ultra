"""Independent rendered pixels, literal SVG and exact RGBA metric controls."""
import base64,hashlib,io,json,pathlib,struct,subprocess,sys,tempfile,xml.etree.ElementTree as ET,zlib
from PIL import Image
ROOT=pathlib.Path(__file__).resolve().parent
def fixture(w,h,rows):
    def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
    raw=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\x00'+bytes(row) for row in rows)))+chunk(b'IEND',b'')
    return base64.b64encode(raw).decode()
with tempfile.TemporaryDirectory(prefix='pocket-raster-qa-') as tmp:
    p=subprocess.Popen([sys.executable,'-I','-B',str(ROOT/'native_raster.py'),'mcp'],cwd=tmp,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,encoding='utf8')
    seq=0;positive=refusals=renders=0
    def ask(m,a):
        global seq
        seq+=1;p.stdin.write(json.dumps({'jsonrpc':'2.0','id':seq,'method':m,'params':a})+'\n');p.stdin.flush()
        r=json.loads(p.stdout.readline());assert r['id']==seq,r;return r
    def call(n,a):return ask('tools/call',{'name':'pocket_native_'+n,'arguments':a})
    def take(n,a):
        global positive
        r=call(n,a);assert 'result' in r,(n,r);positive+=1
        return json.loads(r['result']['content'][0]['text'])
    def reject(n,a):
        global refusals
        assert 'error' in call(n,a),(n,a);refusals+=1
    def render(n,a,expected):
        global renders
        d=take(n,a);v=base64.b64decode(d['svg_base64'],validate=True);q=base64.b64decode(d['png_base64'],validate=True)
        assert hashlib.sha256(v).hexdigest()==d['svg_sha256'] and hashlib.sha256(q).hexdigest()==d['png_sha256']
        e=ET.fromstring(v);assert e.tag.endswith('svg')
        with Image.open(io.BytesIO(q)) as img:
            img.load();assert img.size==expected
            colors=img.convert('RGB').getcolors(img.width*img.height)
            assert colors and len(colors)>4
            if n=='chart':assert any(color==(49,213,171) and count>30 for count,color in colors)
        assert all(not x.tag.endswith('script') and all(not k.lower().startswith('on') and 'href' not in k.lower() for k in x.attrib) for x in e.iter())
        renders+=1;return d,e
    chart={'kind':'bar','values':[-3,0,6,4,-1],'title':'Signed & literal <chart>','width':800,'height':450,'base_color':'#31d5ab'}
    drawing={'width':640,'height':400,'title':'Vector proof','background_color':'#10172a','strokes':[{'color':'#ef8250','weight':12,'closed':True,'points':[{'x':100,'y':200},{'x':700,'y':200},{'x':500,'y':700}]},{'color':'#31d5ab','weight':8,'points':[{'x':100,'y':850},{'x':750,'y':850}]}]}
    heat={'title':'Measured scores','rows':['North','South'],'columns':['A','B'],'values':[[0,20],[79,100]]}
    left=fixture(2,2,[[10,20,30,0,40,50,60,128],[70,80,90,255,100,110,120,255]])
    right=fixture(2,2,[[20,20,30,0,40,50,60,129],[70,80,90,255,100,110,120,255]])
    try:
        ask('initialize',{'protocolVersion':'2025-11-25','capabilities':{},'clientInfo':{'name':'qa','version':'1'}})
        tools=ask('tools/list',{})['result']['tools'];assert {x['name'] for x in tools}=={'pocket_native_'+x for x in ('chart','drawing','heatmap','png_audit','png_compare')}
        for kind in ('bar','line','area','scatter'):
            d,e=render('chart',dict(chart,kind=kind),(800,450));assert e.get('aria-label')==chart['title']
            expected={'bar':'rect','line':'polyline','area':'polygon','scatter':'circle'}[kind];assert any(x.tag.endswith(expected) for x in e.iter())
        d,e=render('drawing',drawing,(640,400));assert e.get('aria-label')==drawing['title'] and any(x.tag.endswith('polygon') for x in e.iter()) and any(x.tag.endswith('polyline') for x in e.iter())
        d,e=render('heatmap',heat,(482,193));assert d['cells']==4 and d['scale']==[0,100] and {'0','20','79','100'}<={x.text for x in e.iter()}
        d=take('png_audit',{'png_base64':left});assert d['pixels']==4 and d['fully_transparent']==1 and d['partially_transparent']==1 and d['opaque']==2 and d['channel_min']==[10,20,30,0] and d['channel_max']==[100,110,120,255]
        assert d['file_sha256']==hashlib.sha256(base64.b64decode(left)).hexdigest()
        d=take('png_compare',{'left_png_base64':left,'right_png_base64':right});assert d['different_pixels']==2 and d['different_channels']==2 and d['absolute_channel_error_sum']==11 and d['max_channel_error']==10 and d['mean_channel_error']==11/16 and not d['pixel_identical']
        d=take('png_compare',{'left_png_base64':left,'right_png_base64':left});assert d['pixel_identical'] and d['file_identical'] and d['absolute_channel_error_sum']==0
        for n,a in [('chart',chart),('drawing',drawing),('heatmap',heat),('png_audit',{'png_base64':left}),('png_compare',{'left_png_base64':left,'right_png_base64':right})]:
            reject(n,{});reject(n,dict(a,extra=True));reject(n,[])
        for n,a in [
            ('chart',dict(chart,values=[1,True])),('chart',dict(chart,kind='pie')),('chart',dict(chart,width=2000)),('chart',dict(chart,base_color='blue')),
            ('drawing',dict(drawing,strokes=[{'color':'#ffffff','weight':4,'points':[{'x':-1,'y':0},{'x':10,'y':10}]}])),
            ('heatmap',dict(heat,values=[[0,20],[79,101]])),('heatmap',dict(heat,rows=['North','North'])),
            ('png_audit',{'png_base64':'not_base64'}),('png_compare',{'left_png_base64':left,'right_png_base64':fixture(1,1,[[0,0,0,255]])}),
            ('unknown',{})]:reject(n,a)
        assert ask('ping',{})['result']=={}
        print(json.dumps({'entrypoints':5,'actual_positive':positive,'refusals':refusals,'actual_png_renders':renders,'exact_pixel_controls':3}))
    finally:p.stdin.close();p.wait(timeout=20);p.stdout.close();p.stderr.close()
