import json,sys,base64,struct,zlib,hashlib
from pathlib import Path
from fractions import Fraction as F
from image_ops import composite,pad
from PIL import __version__
SIG=b'\x89PNG\r\n\x1a\n'
def chunk(k,d):return struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d))
def tiny(p):
 raw=SIG+chunk(b'IHDR',struct.pack('>IIBBBBB',1,1,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(b'\0'+bytes(p)))+chunk(b'IEND',b'')
 return base64.b64encode(raw).decode('ascii')
def parse_tiny(raw):
 # Independent limited parser for these one-pixel output fixtures; not a general decoder.
 if raw[:8]!=SIG:raise ValueError('bad signature')
 i=8;idat=b'';dims=None;complete=False
 while i+12<=len(raw):
  n=struct.unpack('>I',raw[i:i+4])[0];k=raw[i+4:i+8];d=raw[i+8:i+8+n]
  if n>1024 or i+12+n>len(raw) or zlib.crc32(k+d)!=int.from_bytes(raw[i+8+n:i+12+n],'big'):raise ValueError('chunk')
  i+=12+n
  if k==b'IHDR':dims=struct.unpack('>IIBBBBB',d)
  elif k==b'IDAT':idat+=d
  elif k==b'IEND':complete=(i==len(raw) and n==0);break
  else:raise ValueError('unexpected chunk')
 if not complete or dims!=(1,1,8,6,0,0,0):raise ValueError('layout')
 dec=zlib.decompressobj();line=dec.decompress(idat,6)
 if len(line)!=5 or not dec.eof or dec.unused_data or line[0]>4:raise ValueError('row')
 # For exactly one RGBA pixel all predictors are zero regardless of filter.
 return list(line[1:])
def nearest(x):return (2*x.numerator+x.denominator)//(2*x.denominator)
def oracle(base,over):
 a=F(base[3],255);b=F(over[3],255);o=b+a*(1-b)
 if not o:return list(base) # declared output convention for fully transparent over
 return [nearest((F(over[i])*b+F(base[i])*a*(1-b))/o) for i in range(3)]+[nearest(o*255)]
cases=[]
for id,b,o in [('both-half',[0,0,255,128],[255,0,0,128]),('unequal-alpha',[10,30,50,64],[200,150,100,192]),('nearly-transparent',[200,0,30,1],[0,100,220,1]),('transparent-overlay-hidden-color',[12,34,56,128],[200,210,220,0])]:
 a=dict(base_png_base64=tiny(b),overlay_png_base64=tiny(o));r=composite(a);raw=base64.b64decode(r['png_base64'],validate=True)
 expected=oracle(b,o);actual=parse_tiny(raw);integrity=hashlib.sha256(raw).hexdigest()==r['png_sha256'] and hashlib.sha256(bytes(actual)).hexdigest()==r['rgba_sha256'] and (r['width'],r['height'])==(1,1)
 cases.append(dict(id=id,base=b,overlay=o,args=a,expected=expected,actual=actual,integrity=integrity,output_sha256=r['png_sha256'],pass_=expected==actual and integrity))
 if id=='both-half':good=raw
# Straight averaging would give purple/128 rather than source-over.
assert cases[0]['actual']!=[128,0,128,128]
for id,raw in [('truncated',good[:-1]),('wrong-checksum',good[:-1]+bytes([good[-1]^1]))]:
 try:parse_tiny(raw);a='accepted'
 except ValueError:a='refused'
 cases.append(dict(id=id,scope='independent metadata/pixel recognizer only (not native decode)',expected='refused',actual=a,pass_=a=='refused'))
print(json.dumps(dict(target_commit='daefae5d82e2f06337748607a132e0c2f0482b16',target_sha256={f:hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in ['image_ops.py','native_pixels.py']},python=sys.version,pillow=__version__,scope='valid one-pixel synthetic PNG source-over only; malformed never sent to native decoder',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
