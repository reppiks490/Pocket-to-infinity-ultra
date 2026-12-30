#!/usr/bin/env python3
"""Fixed local small PNG transform CLI; explicit static routes only."""
import hashlib,json,pathlib,sys
HERE=pathlib.Path(__file__).resolve().parent
MAX_INPUT=240000
MAX_OUTPUT=1400000
def decode(raw):
    def unique(items):
        data={}
        for k,v in items:
            if k in data or k in ('__proto__','constructor','prototype'):raise ValueError('invalid key')
            data[k]=v
        return data
    def invalid(_):raise ValueError('invalid constant')
    return json.loads(raw.decode('utf8','strict'),object_pairs_hook=unique,parse_constant=invalid)
def encode(x):return json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode('utf8')
def main():
    try:
        pins=decode((HERE/'source_pins.json').read_bytes())
        if set(pins)!={'manifest.json','image_ops.py','../portable_raster/native_pixels.py'}:raise ValueError('wrong source inventory')
        for p,h in pins.items():
            path=HERE/p
            if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest()!=h:raise ValueError('source mismatch')
        sys.path.insert(0,str(HERE.parent/'portable_raster'))
        sys.path.insert(0,str(HERE))
        from image_ops import OPERATIONS
        manifest=decode((HERE/'manifest.json').read_bytes())
        allowed=('image.png_crop','image.png_resize_nearest','image.png_pad','image.png_alpha_composite','image.png_contact_sheet','image.png_palette_histogram')
        if tuple(OPERATIONS)!=allowed or tuple(r['name'] for r in manifest)!=allowed:raise ValueError('wrong route inventory')
        if sys.argv[1:]==['list']:out=encode(manifest)
        elif len(sys.argv)==3 and sys.argv[1]=='call' and sys.argv[2] in allowed:
            raw=sys.stdin.buffer.read(MAX_INPUT+1)
            if len(raw)>MAX_INPUT:raise ValueError('input limit')
            out=encode(OPERATIONS[sys.argv[2]](decode(raw)))
        else:raise ValueError('invalid operation')
        if len(out)>MAX_OUTPUT:raise ValueError('output limit')
        sys.stdout.buffer.write(out+b'\n')
    except Exception:
        print('Invalid or unsupported bounded PNG operation',file=sys.stderr);raise SystemExit(2) from None
if __name__=='__main__':main()
