import json,sys,hashlib,base64,struct,zlib
from pathlib import Path
from native_pixels import audit,compare
SIG=b'\x89PNG\r\n\x1a\n'
def chunk(k,d):return struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d))
def png(w,h,color,rows,extra=b''):
 raw=SIG+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,color,0,0,0))+extra+chunk(b'IDAT',zlib.compress(b''.join(b'\x00'+bytes(row) for row in rows)))+chunk(b'IEND',b'')
 return base64.b64encode(raw).decode('ascii')
# Palette three literal entries, short tRNS alpha list: last entry is opaque by default.
p=png(2,2,3,[[0,1],[2,1]],chunk(b'PLTE',bytes([10,20,30,40,50,60,70,80,90]))+chunk(b'tRNS',bytes([0,128])))
pixels=[[10,20,30,0,40,50,60,128],[70,80,90,255,40,50,60,128]]
r=png(2,2,6,pixels)
changed=png(2,2,6,[[11]+pixels[0][1:],pixels[1]])
la=png(2,1,4,[[20,0,200,128]])
cases=[]
def check(id,fn,args,expected):
 x=fn(args);actual={k:x[k] for k in expected}
 cases.append(dict(id=id,args=args,expected=expected,actual=actual,pass_=actual==expected))
check('palette-trns-default-opaque',audit,dict(png_base64=p),dict(width=2,height=2,pixels=4,decoded_mode='P',fully_transparent=1,partially_transparent=2,opaque=1,channel_min=[10,20,30,0],channel_max=[70,80,90,255],rgba_sha256=hashlib.sha256(bytes(pixels[0]+pixels[1])).hexdigest()))
check('palette-vs-rgba-exact-pixels',compare,dict(left_png_base64=p,right_png_base64=r),dict(pixel_identical=True,file_identical=False,different_pixels=0,different_channels=0,absolute_channel_error_sum=0,max_channel_error=0))
check('hidden-rgb-distinct',compare,dict(left_png_base64=p,right_png_base64=changed),dict(pixel_identical=False,file_identical=False,different_pixels=1,different_channels=1,absolute_channel_error_sum=1,max_channel_error=1))
check('gray-alpha-expands-channels',audit,dict(png_base64=la),dict(width=2,height=1,pixels=2,decoded_mode='LA',fully_transparent=1,partially_transparent=1,opaque=0,channel_min=[20,20,20,0],channel_max=[200,200,200,128],rgba_sha256=hashlib.sha256(bytes([20,20,20,0,200,200,200,128])).hexdigest()))
assert cases[2]['actual']['different_pixels']==1 # wrong perceptual/alpha-only pixel equality would incorrectly return zero
print(json.dumps(dict(target_commit='b5a2ec877391b710e84a3487b6f91e3673b2d107',target_sha256=hashlib.sha256(Path('native_pixels.py').read_bytes()).hexdigest(),python=sys.version,scope='valid tiny synthetic palette and grayscale PNG metadata/decoded pixels only; no malformed decoder invocation or rendering',cases=cases,passed=sum(c['pass_'] for c in cases)),indent=2));sys.exit(not all(c['pass_'] for c in cases))
