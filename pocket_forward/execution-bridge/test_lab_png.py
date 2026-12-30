"""Independent PNG fixtures and malformed-file cases for the bounded decoder."""
import base64
import io
import math
import random
import struct
import unittest
import zlib

from PIL import Image

from lab_core import Refused, TOOLS
from lab_png import png_read, _paeth


_SIG=b"\x89PNG\r\n\x1a\n"
def chunk(name,payload):
    return struct.pack(">I",len(payload))+name+payload+struct.pack(">I",zlib.crc32(name+payload)&0xffffffff)


def filtered(width,height,depth,ctype,values,filters=None,palette=None,trns=None,extra=()):
    channels={0:1,2:3,3:1,4:2,6:4}[ctype]
    stride=(width*channels*depth+7)//8
    lines=[]
    for y in range(height):
        row=bytearray()
        if depth<8:
            acc=0;bits=0
            for value in values[y]:
                acc=(acc<<depth)|value;bits+=depth
                if bits==8:row.append(acc);acc=bits=0
            if bits:row.append(acc<<(8-bits))
        else:
            for value in values[y]:
                components=value if isinstance(value,(list,tuple)) else (value,)
                for component in components:
                    if depth==8:row.append(component)
                    else:row.extend(struct.pack(">H",component))
        assert len(row)==stride
        lines.append(row)
    raw=bytearray();previous=bytearray(stride);bpp=max(1,(channels*depth+7)//8)
    for y,src in enumerate(lines):
        mode=(filters or [0]*height)[y]
        out=bytearray(stride)
        for i,v in enumerate(src):
            left=src[i-bpp] if i>=bpp else 0
            up=previous[i]
            ul=previous[i-bpp] if i>=bpp else 0
            predictor=[0,left,up,(left+up)//2,_paeth(left,up,ul)][mode]
            out[i]=(v-predictor)&255
        raw.append(mode);raw.extend(out);previous=src
    header=struct.pack(">IIBBBBB",width,height,depth,ctype,0,0,0)
    chunks=[chunk(b"IHDR",header)]
    if palette is not None:chunks.append(chunk(b"PLTE",bytes(c for triple in palette for c in triple)))
    if trns is not None:chunks.append(chunk(b"tRNS",trns))
    chunks.extend(extra)
    chunks.append(chunk(b"IDAT",zlib.compress(raw,9)))
    chunks.append(chunk(b"IEND",b""))
    return _SIG+b"".join(chunks)


def encoded(raw):
    return base64.b64encode(raw).decode()


def pixel_png(width,height,depth,ctype,values,**kw):
    return encoded(filtered(width,height,depth,ctype,values,**kw))


def hexrow(row):
    return ["#%02X%02X%02X"%tuple(x) for x in row]


class PNGRead(unittest.TestCase):
    def test_registered_example_and_default(self):
        self.assertIn("raster.png_read",TOOLS)
        op=TOOLS["raster.png_read"]
        self.assertEqual(png_read(**op.example),{**op.expected,"matte":"#FFFFFF"})
        self.assertEqual(png_read(op.example["data"])["colors"],op.expected["colors"])

    def test_channels_filters_and_independent_pillow(self):
        random.seed(991)
        for depth,ctype in [(1,0),(2,0),(4,0),(8,0),(16,0),(8,2),(16,2),
                            (1,3),(2,3),(4,3),(8,3),(8,4),(16,4),(8,6),(16,6)]:
            with self.subTest(depth=depth,ctype=ctype):
                width,height=5,5
                if ctype==3:
                    palette=[(4,20,255),(254,12,2),(17,125,67),(240,230,32)][:min(4,1<<depth)]
                    values=[[random.randrange(min(4,1<<depth)) for _ in range(width)] for _ in range(height)]
                    raw=filtered(width,height,depth,ctype,values,filters=[0,1,2,3,4],palette=palette)
                else:
                    maxv=(1<<depth)-1
                    n={0:1,2:3,4:2,6:4}[ctype]
                    values=[]
                    for _ in range(height):
                        values.append([tuple(random.randrange(maxv+1) for _ in range(n-1)) + ((maxv,) if ctype in (4,6) else tuple()) if ctype in (4,6) else tuple(random.randrange(maxv+1) for _ in range(n)) for _ in range(width)])
                    if n==1:values=[[x[0] for x in row] for row in values]
                    raw=filtered(width,height,depth,ctype,values,filters=[0,1,2,3,4])
                got=png_read(encoded(raw),max_pixels=100)
                img=Image.open(io.BytesIO(raw)).convert("RGB")
                expected=[[f"#{img.getpixel((x,y))[0]:02X}{img.getpixel((x,y))[1]:02X}{img.getpixel((x,y))[2]:02X}"
                           for x in range(width)] for y in range(height)]
                for gy, row in enumerate(got["colors"]):
                    for gx, color in enumerate(row):
                        actual=tuple(int(color[i:i+2],16) for i in (1,3,5))
                        reference=img.getpixel((gx,gy))
                        if ctype==0 and depth==16:
                            value=(values[gy][gx]+128)//257
                            reference=(value,value,value)
                        self.assertLessEqual(max(abs(actual[c]-reference[c]) for c in range(3)),1)
                self.assertEqual(got["width"],width)
                self.assertFalse(got["downsampled"])

    def test_palette_transparency_and_transparent_matte(self):
        raw=pixel_png(4,1,2,3,[[0,1,2,3]],palette=[(255,0,0),(0,255,0),(0,0,255),(0,0,0)],trns=b"\xff\x80\x00\x00")
        got=png_read(raw,matte="#FFFFFF",max_pixels=20)
        self.assertEqual(got["colors"][0][0],"#FF0000")
        self.assertEqual(got["colors"][0][2],"#FFFFFF")
        self.assertEqual(got["colors"][0][3],"#FFFFFF")
        # A half transparent green composited in linear light.
        self.assertEqual(got["colors"][0][1],"#BBFFBB")
        gray=pixel_png(2,1,8,0,[[0,255]],trns=struct.pack(">H",0))
        self.assertEqual(png_read(gray)["colors"],[["#FFFFFF","#FFFFFF"]])
        rgb=pixel_png(1,1,8,2,[[(10,20,30)]],trns=struct.pack(">HHH",10,20,30))
        self.assertEqual(png_read(rgb)["colors"],[["#FFFFFF"]])

    def test_area_mixing_and_aspect(self):
        raw=pixel_png(2,2,8,2,[[(255,0,0),(0,0,255)],[(255,0,0),(0,0,255)]])
        got=png_read(raw,max_pixels=1)
        self.assertEqual((got["width"],got["height"],got["downsampled"]),(1,1,True))
        self.assertEqual(got["colors"],[["#BC00BC"]])
        long=pixel_png(100,1,8,0,[[i*255//99 for i in range(100)]])
        got=png_read(long,max_pixels=10)
        self.assertLessEqual(got["width"]*got["height"],10)
        self.assertTrue(got["downsampled"])

    def test_crcs_order_encoding_and_malformed_frames(self):
        valid=filtered(1,1,8,0,[[33]])
        damaged=bytearray(valid);damaged[29]^=1
        cases=[b"",b"x",b"\x89PNG",bytes(damaged),
               valid[:-3],valid+b"after",
               filtered(1,1,8,0,[[1]],extra=[chunk(b"acTL",struct.pack(">II",1,0))]),
               filtered(1,1,8,0,[[1]],extra=[chunk(b"ABCD",b"")])]
        # Interlace and unsupported compression are refused.
        for bad_ihdr in [struct.pack(">IIBBBBB",1,1,8,0,0,0,1),
                         struct.pack(">IIBBBBB",1,1,8,0,1,0,0),
                         struct.pack(">IIBBBBB",1,1,3,0,0,0,0)]:
            cases.append(_SIG+chunk(b"IHDR",bad_ihdr)+chunk(b"IDAT",zlib.compress(b"\0x"))+chunk(b"IEND",b""))
        for raw in cases:
            with self.subTest(size=len(raw)):
                with self.assertRaises((Refused,ValueError)):
                    png_read(encoded(raw))
        with self.assertRaises((Refused,ValueError)):
            png_read("!"*40)
        with self.assertRaises((Refused,ValueError)):
            png_read(encoded(valid),matte="red")
        for limit in [0,2401,True]:
            with self.assertRaises((Refused,ValueError)):
                png_read(encoded(valid),max_pixels=limit)

    def test_declared_sizes_are_bounded_before_decode(self):
        for w,h in [(0,1),(1,0),(8193,1),(4097,1025)]:
            raw=_SIG+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(b"x"))+chunk(b"IEND",b"")
            with self.assertRaises((Refused,ValueError)):
                png_read(encoded(raw))

    def test_decoder_never_executes_metadata_and_skips_valid_ancillary(self):
        raw=filtered(1,1,8,0,[[80]],extra=[chunk(b"tEXt",b"Title\x00<script>alert(1)</script>")])
        self.assertEqual(png_read(encoded(raw))["colors"],[["#505050"]])
        data=encoded(raw)
        result=png_read(data)
        self.assertNotIn("data",result)
        self.assertNotIn("metadata",result)


if __name__=="__main__":
    unittest.main()

