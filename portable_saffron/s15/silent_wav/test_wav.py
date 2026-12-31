import io,json,struct,subprocess,sys,unittest,wave
from pathlib import Path
SCRIPT=Path(__file__).with_name("silent_wav.py")
def run(r,c,w,f):
    return subprocess.run([sys.executable,str(SCRIPT)],input=json.dumps({"sample_rate":r,"channels":c,"sample_width":w,"frames":f}).encode(),capture_output=True)
class Silence(unittest.TestCase):
    def refuse(self,*a):
        p=run(*a);self.assertEqual((p.returncode,p.stdout),(2,b""));self.assertTrue(p.stderr.startswith(b"Invalid input:"))
    def decode(self,r,c,w,f):
        p=run(r,c,w,f);self.assertEqual(p.returncode,0)
        with wave.open(io.BytesIO(p.stdout),"rb") as q:
            self.assertEqual((q.getframerate(),q.getnchannels(),q.getsampwidth(),q.getnframes(),q.getcomptype()),(r,c,w,f,"NONE"))
            raw=q.readframes(f+1)
        self.assertEqual(raw,(b"\x80" if w==1 else b"\x00\x00")*c*f)
        self.assertEqual(struct.unpack_from("<I",p.stdout,4)[0],len(p.stdout)-8)
        self.assertEqual(struct.unpack_from("<I",p.stdout,40)[0],len(raw))
        self.assertEqual(len(p.stdout),44+len(raw)+(len(raw)%2))
        if len(raw)%2:self.assertEqual(p.stdout[-1],0)
        return p.stdout
    def test_stereo16(self):self.decode(8000,2,2,800)
    def test_mono8(self):self.decode(44100,1,1,7)
    def test_max(self):self.decode(48000,2,2,48000)
    def test_one_frame(self):self.decode(8000,1,2,1)
    def test_determinism(self):self.assertEqual(self.decode(8000,1,1,11),self.decode(8000,1,1,11))
    def test_invalid_width(self):self.refuse(8000,1,3,1)
    def test_invalid_counts(self):self.refuse(8000,True,2,1);self.refuse(8000,1,2,0);self.refuse(8000,1,2,48001)
    def test_invalid_rate(self):self.refuse(0,1,2,1);self.refuse(48001,1,2,1)
if __name__=="__main__":unittest.main()
