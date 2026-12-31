import json,struct,subprocess,sys,unittest,zlib
from pathlib import Path
SCRIPT=Path(__file__).with_name("grid_png.py")
def run(w,h,p):
    return subprocess.run([sys.executable,str(SCRIPT)],input=json.dumps({"width":w,"height":h,"pixels":p}).encode(),capture_output=True)
def decode_fixed(raw):
    assert raw[:8]==b"\x89PNG\r\n\x1a\n"
    pos=8;chunks=[]
    while pos<len(raw):
        length=struct.unpack(">I",raw[pos:pos+4])[0]
        kind=raw[pos+4:pos+8];data=raw[pos+8:pos+8+length]
        crc=struct.unpack(">I",raw[pos+8+length:pos+12+length])[0]
        assert zlib.crc32(kind+data)&0xffffffff==crc
        chunks.append((kind,data));pos+=12+length
    assert [k for k,d in chunks]==[b"IHDR",b"IDAT",b"IEND"]
    w,h,depth,ct,cmp,filt,inter=struct.unpack(">IIBBBBB",chunks[0][1])
    assert (depth,ct,cmp,filt,inter)==(8,6,0,0,0)
    scan=zlib.decompress(chunks[1][1]);assert len(scan)==h*(w*4+1)
    assert all(scan[i*(w*4+1)]==0 for i in range(h))
    return w,h,b"".join(scan[i*(w*4+1)+1:(i+1)*(w*4+1)] for i in range(h))
class PNG(unittest.TestCase):
    def refuse(self,w,h,p):
        q=run(w,h,p);self.assertEqual((q.returncode,q.stdout),(2,b""));self.assertTrue(q.stderr.startswith(b"Invalid input:"))
    def test_rows_and_alpha(self):
        colors=["#FF000000","#0000FF80","#00FF00FF","#FF00FFFF"]
        r=run(2,2,colors);self.assertEqual(r.returncode,0)
        self.assertEqual(decode_fixed(r.stdout),(2,2,bytes.fromhex("".join(x[1:] for x in colors))))
    def test_deterministic(self):
        a=run(1,1,["#01020304"]);b=run(1,1,["#01020304"]);self.assertEqual(a.returncode,0);self.assertEqual(a.stdout,b.stdout)
    def test_order(self):
        a=run(2,1,["#FFFFFFFF","#00000000"]);b=run(2,1,["#00000000","#FFFFFFFF"])
        self.assertNotEqual(a.stdout,b.stdout)
    def test_max(self):
        r=run(32,32,["#ABCDEF80"]*1024);self.assertEqual(r.returncode,0)
        self.assertEqual(decode_fixed(r.stdout),(32,32,bytes.fromhex("ABCDEF80")*1024))
    def test_bad_dims(self):self.refuse(True,1,["#00000000"]);self.refuse(33,1,[])
    def test_bad_pixel_count(self):self.refuse(2,2,["#00000000"])
    def test_bad_color(self):self.refuse(1,1,["#000000"])
    def test_transparent_rgb_not_cleared(self):
        r=run(1,1,["#12345600"]);self.assertEqual(decode_fixed(r.stdout)[2],bytes.fromhex("12345600"))
if __name__=="__main__":unittest.main()
