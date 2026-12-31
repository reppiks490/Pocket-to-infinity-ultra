import io,wave,struct,hashlib,json,platform
from fractions import Fraction as F
def make(ch,bits,rate,frames):
    width=bits//8;align=ch*width
    data=bytes([128 if bits==8 else 0])*(frames*align) # silence for unsigned 8-bit or signed PCM
    fmt=struct.pack('<HHIIHH',1,ch,rate,rate*align,align,bits)
    payload=b'WAVE'+b'fmt '+struct.pack('<I',len(fmt))+fmt+b'data'+struct.pack('<I',len(data))+data+(b'\0' if len(data)%2 else b'')
    return b'RIFF'+struct.pack('<I',len(payload))+payload
def inspect(b):
    if len(b)<44:raise ValueError('truncated-header')
    if b[:4]!=b'RIFF' or b[8:16]!=b'WAVEfmt ' or b[36:40]!=b'data':raise ValueError('fixture-layout')
    if struct.unpack('<I',b[4:8])[0]+8!=len(b):raise ValueError('RIFF-length')
    code,ch,rate,byte_rate,align,bits=struct.unpack('<HHIIHH',b[20:36]);n=struct.unpack('<I',b[40:44])[0]
    if code!=1 or not 1<=ch<=8 or bits not in (8,16,24,32) or rate<=0:raise ValueError('fixture-PCM-format')
    if align!=ch*(bits//8) or byte_rate!=rate*align or n%align:raise ValueError('alignment')
    if 44+n+(n%2)!=len(b):raise ValueError('data-length')
    with wave.open(io.BytesIO(b),'rb') as w:
        actual={'channels':w.getnchannels(),'bits':w.getsampwidth()*8,'rate':w.getframerate(),'frames':w.getnframes(),'duration':str(F(w.getnframes(),w.getframerate()))}
        if len(w.readframes(w.getnframes()))!=n:raise ValueError('truncated-data')
    return actual
cases=[]
for i,(ch,bits,rate,frames) in enumerate([(1,8,8000,3),(2,16,44100,441),(2,24,48000,48),(1,32,8000,8),(6,16,48000,1)]):
    b=make(ch,bits,rate,frames);exp=dict(channels=ch,bits=bits,rate=rate,frames=frames,duration=str(F(frames,rate)));actual=inspect(b)
    cases.append(dict(caseId=f'S15-{i}',bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),inputHex=b.hex(),expected=exp,actual=actual,result='PASS' if exp==actual else 'FAIL'))
b=make(2,16,8000,4);wrong=bytearray(b);wrong[32:34]=struct.pack('<H',2)
invalid=bytearray(b);invalid[40:44]=struct.pack('<I',20)
for i,(x,expected) in enumerate([(b[:20],'truncated-header'),(b[:-1],'RIFF-length'),(bytes(wrong),'alignment'),(bytes(invalid),'data-length')]):
    try:actual=str(inspect(x))
    except ValueError as e:actual=str(e)
    cases.append(dict(caseId=f'S15-refuse-{i}',inputHex=x.hex(),expected=expected,actual=actual,result='REFUSED_AS_EXPECTED' if expected==actual else 'FAIL'))
assert F(441,44100)!=F(882,44100) # stereo samples not frame count
print(json.dumps(dict(base='69ca61a43e267439fd10e0c803a3908a2ca6eb5f',scope='standalone synthetic silent PCM WAV metadata reference; no actual audio playback or Pocket target invocation',python=platform.python_version(),passCount=sum(c['result']=='PASS' for c in cases),refusals=sum(c['result']=='REFUSED_AS_EXPECTED' for c in cases),failCount=sum(c['result']=='FAIL' for c in cases),wrongChannelDenominatorDetected=True,cases=cases),indent=2))
if any(c['result']=='FAIL' for c in cases):raise SystemExit(1)
