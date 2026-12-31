"""Encode explicit synthetic row-major RGBA pixels as a minimal lossless PNG."""
import json,re,struct,sys,zlib
LIMIT=65536
COLOR=re.compile(r"#[0-9A-Fa-f]{8}\Z")
def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate JSON field")
        d[k]=v
    return d
def chunk(kind,data):
    return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
def encode(raw):
    if len(raw)>LIMIT:raise ValueError("input exceeds 65536 bytes")
    a=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if type(a) is not dict or set(a)!={"width","height","pixels"}:raise ValueError("expected width,height,pixels")
    w,h,p=a["width"],a["height"],a["pixels"]
    if type(w) is not int or type(h) is not int or not 1<=w<=32 or not 1<=h<=32:raise ValueError("dimensions must be integer 1–32")
    if type(p) is not list or len(p)!=w*h:raise ValueError("pixel count mismatch")
    if any(type(x) is not str or not COLOR.fullmatch(x) for x in p):raise ValueError("pixels must be #RRGGBBAA")
    pixels=bytes.fromhex("".join(x[1:] for x in p))
    scan=b"".join(b"\x00"+pixels[i*w*4:(i+1)*w*4] for i in range(h))
    header=struct.pack(">IIBBBBB",w,h,8,6,0,0,0)
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",header)+chunk(b"IDAT",zlib.compress(scan,9))+chunk(b"IEND",b"")
def main():
    try:data=encode(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError) as e:
        print("Invalid input:",e,file=sys.stderr);return 2
    sys.stdout.buffer.write(data);return 0
if __name__=="__main__":raise SystemExit(main())
