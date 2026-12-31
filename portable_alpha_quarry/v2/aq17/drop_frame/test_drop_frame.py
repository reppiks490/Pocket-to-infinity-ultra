import sys,json,unittest,subprocess,pathlib,random
if "SOURCE" not in globals():SOURCE=pathlib.Path(__file__).with_name("drop_frame.py").read_text()
def cli(req=None,raw=None):
    r=subprocess.run([sys.executable,"-I","-B","-c",SOURCE],input=raw if raw is not None else json.dumps(req).encode(),capture_output=True,timeout=10)
    return r.returncode,json.loads(r.stdout)
def req(rate,field,values):
    return {"rate":rate,field:values}
class Test(unittest.TestCase):
    def check(self,rate,pairs):
        frames,labels=zip(*pairs)
        for field,values in (("frames",frames),("labels",labels)):
            rc,o=cli(req(rate,field,values));self.assertEqual(rc,0)
            self.assertEqual([(x["frame"],x["label"]) for x in o["items"]],pairs)
    def test_known(self):
        self.check("30000/1001",[(0,"00:00:00;00"),(1799,"00:00:59;29"),(1800,"00:01:00;02"),(17981,"00:09:59;29"),(17982,"00:10:00;00"),(107891,"00:59:59;29"),(107892,"01:00:00;00"),(2589407,"23:59:59;29")])
        self.check("60000/1001",[(0,"00:00:00;00"),(3599,"00:00:59;59"),(3600,"00:01:00;04"),(35963,"00:09:59;59"),(35964,"00:10:00;00"),(215783,"00:59:59;59"),(215784,"01:00:00;00"),(5178815,"23:59:59;59")])
    def test_all_minute_boundaries(self):
        for nominal,rate,drop in [(30,"30000/1001",2),(60,"60000/1001",4)]:
            index=0;pairs=[]
            for minute in range(1440):
                h,m=divmod(minute,60);skip=drop if m%10 else 0
                pairs.append((index,f"{h:02}:{m:02}:00;{skip:02}"))
                # Count the legal labels for this minute by enumerating second/frame slots.
                length=sum(1 for sec in range(60) for f in range(nominal) if sec or f>=skip)
                index+=length
                pairs.append((index-1,f"{h:02}:{m:02}:59;{nominal-1:02}"))
            self.check(rate,pairs)
    def test_seeded_interior(self):
        r=random.Random(17)
        for nominal,rate,drop in [(30,"30000/1001",2),(60,"60000/1001",4)]:
            index=0;pairs=[]
            for minute in range(1440):
                h,m=divmod(minute,60);skip=drop if m%10 else 0
                # Build legal labels for selected sample minutes independently of inverse.
                if minute%19==0:
                    labels=[f"{h:02}:{m:02}:{s:02};{f:02}" for s in range(60) for f in range(nominal) if s or f>=skip]
                    j=r.randrange(len(labels));pairs.append((index+j,labels[j]))
                index+=60*nominal-skip
            self.check(rate,pairs)
    def test_refusal(self):
        for rate,nominal,drop,limit in [("30000/1001",30,2,2589408),("60000/1001",60,4,5178816)]:
            for label in ["00:01:00;00",f"00:59:00;{drop-1:02}","24:00:00;00","00:60:00;00","00:00:60;00",f"00:00:00;{nominal:02}","0:00:00;00","00:00:00:00"," 00:00:00;00","００:00:00;00"]:
                self.assertEqual(cli(req(rate,"labels",[label])),(2,{"error":"invalid_request"}))
            for v in [-1,limit,True,1.0,"1"]:
                self.assertEqual(cli(req(rate,"frames",[v])),(2,{"error":"invalid_request"}))
        for a in [req("29.97","frames",[1]),req("30000/1001","frames",[]),req("30000/1001","frames",[0]*4097),{"rate":"30000/1001","frames":[0],"labels":["00:00:00;00"]}]:
            self.assertEqual(cli(a),(2,{"error":"invalid_request"}))
        self.assertEqual(cli(raw=b'{"rate":"30000/1001","frames":[0],"frames":[1]}'),(2,{"error":"invalid_request"}))
    def test_batch_limit(self):
        rc,o=cli(req("30000/1001","frames",[0]*4096));self.assertEqual(rc,0);self.assertEqual(len(o["items"]),4096);self.assertEqual(o["items"][-1],{"frame":0,"label":"00:00:00;00"})
if __name__=="__main__":unittest.main()
