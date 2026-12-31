import struct,zlib,hashlib,json,platform
from fractions import Fraction as F
SIG=b'\x89PNG\r\n\x1a\n'
def chunk(tag,payload):
    return struct.pack('>I',len(payload))+tag+payload+struct.pack('>I',zlib.crc32(tag+payload))
def make(w,h,color):
    channels={0:1,2:3,4:2,6:4}[color]
    ih=struct.pack('>IIBBBBB',w,h,8,color,0,0,0)
    pixels=b''.join(b'\0'+bytes((i%256 for i in range(w*channels))) for _ in range(h))
    return SIG+chunk(b'IHDR',ih)+chunk(b'IDAT',zlib.compress(pixels))+chunk(b'IEND',b'')
def metadata(data):
    if len(data)<33:raise ValueError('header-truncated')
    if data[:8]!=SIG or data[8:16]!=b'\0\0\0\rIHDR':raise ValueError('signature-or-IHDR')
    if zlib.crc32(data[12:29])!=struct.unpack('>I',data[29:33])[0]:raise ValueError('IHDR-CRC')
    w,h,depth,color,compression,filter_method,interlace=struct.unpack('>IIBBBBB',data[16:29])
    if not 1<=w<=4096 or not 1<=h<=4096:raise ValueError('bounded-dimensions')
    if depth!=8 or color not in (0,2,4,6) or compression or filter_method or interlace:raise ValueError('fixture-format-unsupported')
    return dict(width=w,height=h,channels={0:1,2:3,4:2,6:4}[color],alphaChannel=color in (4,6),scope='IHDR only')
def contain(w,h,boxw,boxh):
    scale=min(F(boxw,w),F(boxh,h))
    return [str(w*scale),str(h*scale)]
cases=[]
for i,(w,h,c,channels,alpha,expectedfit) in enumerate([(4,2,6,4,True,['3','3/2']),(2,4,2,3,False,['3/2','3']),(2,2,0,1,False,['3','3']),(3,2,4,2,True,['3','2'])]):
    data=make(w,h,c);expected=dict(width=w,height=h,channels=channels,alphaChannel=alpha,scope='IHDR only')
    actual=metadata(data);fit=contain(w,h,3,3)
    cases.append(dict(caseId=f'S14-{i}',inputHex=data.hex(),bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),expected=expected,actual=actual,expectedContain3x3=expectedfit,actualContain3x3=fit,result='PASS' if actual==expected and fit==expectedfit else 'FAIL'))
data=make(2,2,6)
corrupt=bytearray(data);corrupt[29]^=1
for i,(b,reason) in enumerate([(data[:32],'header-truncated'),(bytes(corrupt),'IHDR-CRC'),(b'\0'*33,'signature-or-IHDR'),(SIG+chunk(b'IHDR',struct.pack('>IIBBBBB',0,2,8,6,0,0,0)),'bounded-dimensions')]):
    try:actual=str(metadata(b))
    except ValueError as exc:actual=str(exc)
    cases.append(dict(caseId=f'S14-refuse-{i}',inputHex=b.hex(),expected=reason,actual=actual,result='REFUSED_AS_EXPECTED' if actual==reason else 'FAIL'))
assert contain(4,2,3,3)!=['3','3'] # stretching is not contain.
print(json.dumps(dict(base='69ca61a43e267439fd10e0c803a3908a2ca6eb5f',scope='standalone synthetic PNG IHDR metadata and aspect-fit reference only; no pixel decode or target invoked',python=platform.python_version(),passCount=sum(c['result']=='PASS' for c in cases),refusals=sum(c['result']=='REFUSED_AS_EXPECTED' for c in cases),failCount=sum(c['result']=='FAIL' for c in cases),wrongStretchDetected=True,cases=cases),indent=2))
if any(c['result']=='FAIL' for c in cases):raise SystemExit(1)
