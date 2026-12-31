"""Generate a bounded original silent PCM RIFF/WAVE, no music or recording."""
import json,struct,sys
LIMIT=4096
def unique(items):
    out={}
    for k,v in items:
        if k in out:raise ValueError("duplicate JSON field")
        out[k]=v
    return out
def encode(raw):
    if len(raw)>LIMIT:raise ValueError("input exceeds 4096 bytes")
    a=json.loads(raw.decode("utf8"),object_pairs_hook=unique)
    if type(a) is not dict or set(a)!={"sample_rate","channels","sample_width","frames"}:raise ValueError("invalid envelope")
    r,c,w,f=(a[k] for k in ("sample_rate","channels","sample_width","frames"))
    if not all(type(x) is int for x in (r,c,w,f)) or not 1<=r<=48000 or c not in (1,2) or w not in (1,2) or not 1<=f<=48000:raise ValueError("unsupported PCM parameters")
    align=c*w
    payload=(b"\x80" if w==1 else b"\x00\x00")*c*f
    pad=b"\x00" if len(payload)%2 else b""
    fmt=struct.pack("<HHIIHH",1,c,r,r*align,align,w*8)
    body=b"WAVEfmt "+struct.pack("<I",len(fmt))+fmt+b"data"+struct.pack("<I",len(payload))+payload+pad
    return b"RIFF"+struct.pack("<I",len(body))+body
def main():
    try:out=encode(sys.stdin.buffer.read(LIMIT+1))
    except (ValueError,UnicodeError,RecursionError) as e:
        print("Invalid input:",e,file=sys.stderr);return 2
    sys.stdout.buffer.write(out);return 0
if __name__=="__main__":raise SystemExit(main())
