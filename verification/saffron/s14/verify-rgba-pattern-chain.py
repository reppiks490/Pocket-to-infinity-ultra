"""Exact bounded RGBA grid/PNG composition; only generated PNGs parsed."""
import hashlib,json,subprocess,sys,struct,zlib
from pathlib import Path
from fractions import Fraction
from collections import Counter
root=Path(sys.argv[1]).resolve()
pins={"grid_png.py":"dc5a4e6060512109d13022c7efc6cff128912c450ced39db13704d83563009c6","saffron_rgba_audit.py":"a7b0ba2d8059929b41d6fce4558b06ac0a158813aede86b7bbd3ff1423c89ec9"}
def sha(x):return hashlib.sha256(x).hexdigest()
for n,h in pins.items():assert sha((root/n).read_bytes())==h
def run(f,raw):
    r=subprocess.run([sys.executable,str(root/f)],input=raw,capture_output=True)
    assert r.returncode==0,r.stderr
    return r.stdout
def parse_generated(raw,w,h):
    assert raw[:8]==b"\x89PNG\r\n\x1a\n"
    cursor=8;chunks={}
    for expected in (b"IHDR",b"IDAT",b"IEND"):
        n=int.from_bytes(raw[cursor:cursor+4],"big");kind=raw[cursor+4:cursor+8]
        v=raw[cursor+8:cursor+8+n];crc=int.from_bytes(raw[cursor+8+n:cursor+12+n],"big")
        assert kind==expected and len(v)==n and zlib.crc32(kind+v)==crc
        chunks[kind]=v;cursor+=n+12
    assert cursor==len(raw) and chunks[b"IEND"]==b""
    assert chunks[b"IHDR"]==struct.pack(">IIBBBBB",w,h,8,6,0,0,0)
    scan=zlib.decompress(chunks[b"IDAT"])
    rows=[scan[i:i+4*w+1] for i in range(0,len(scan),4*w+1)]
    assert len(rows)==h and all(len(r)==4*w+1 and r[0]==0 for r in rows)
    return b"".join(r[1:] for r in rows)
cases=[]
for w,h in [(32,32),(1,32),(32,1),(17,19)]:
    # Vary each channel, preserve hidden RGB, alpha edges and intermediate values.
    expected=bytes(v for y in range(h) for x in range(w) for v in ((x*17+y*3)%256,(x*7+y*19)%256,(x*11+y*13)%256,[0,1,127,254,255][(x+2*y)%5]))
    p=[expected[i:i+4] for i in range(0,len(expected),4)]
    raw=json.dumps({"width":w,"height":h,"pixels":["#"+v.hex() for v in p]},separators=(",",":")).encode()
    audit=json.loads(run("saffron_rgba_audit.py",raw));png=run("grid_png.py",raw);decoded=parse_generated(png,w,h)
    assert decoded==expected and audit["rgba_bytes_sha256"]==sha(expected)
    assert audit["aspect_ratio"]==str(Fraction(w,h))
    alphas=Counter("transparent" if v[3]==0 else "opaque" if v[3]==255 else "partial" for v in p)
    assert audit["alpha_counts"]=={k:alphas[k] for k in ("transparent","partial","opaque")}
    expected_palette=Counter("#"+v.hex().upper() for v in p)
    assert expected_palette==Counter({c["rgba"]:c["count"] for c in audit["palette"]})
    # Wrong alpha clearing and RGB channel swap must disagree on these images.
    cleared=b"".join(bytes(4) if v[3]==0 else v for v in p)
    swapped=b"".join(bytes((v[2],v[1],v[0],v[3])) for v in p)
    assert cleared!=expected and swapped!=expected
    cases.append({"width":w,"height":h,"pixel_count":w*h,"raw_sha256":sha(expected),"png_sha256":sha(png),"png_bytes":len(png),"alpha_counts":audit["alpha_counts"],"distinct_palette":len(expected_palette),"cleared_alpha_mutant_differs":True,"swapped_channel_mutant_differs":True})
print(json.dumps({"schema":"saffron-rgba-pattern-chain-v1","source_refs":{"grid_png.py":"83756cc758a80a5ff9895c649ac47529ddeb171f","saffron_rgba_audit.py":"68e2d01c6b83d4d72a7ea6c371ce943fd99c47b9"},"pins":pins,"cases":cases,"total_pixels":sum(c["pixel_count"] for c in cases),"grade":"actual isolated original PNG and direct adopted grid audit","limitations":"Only exact generated noninterlaced RGBA format; no untrusted file parsing or visual rendering; no native Pocket invocation or deployment."},indent=2,sort_keys=True))
