import json, unittest, subprocess, sys
from fractions import Fraction as F
from pathlib import Path
script=Path(__file__).with_name("weighted_trim.py")
def call(rows,t="1/4"):
    raw=json.dumps({"trim_each_tail":t,"observations":[{"value":str(v),"weight":str(w)} for v,w in rows]}).encode()
    p=subprocess.run([sys.executable,"-B",str(script)],input=raw,capture_output=True,timeout=5)
    if p.returncode!=0:raise AssertionError(p.stderr)
    return json.loads(p.stdout)
class Tests(unittest.TestCase):
    def test_outlier(self):
        r=call([(0,1),(10,2),(100,1)])
        self.assertEqual((r.get("mean"),r.get("trimmed_mean"),r.get("winsorized_mean")),("30","10","10"))
    def test_fractional_boundary(self):
        r=call([(0,1),(10,2),(100,1)],"1/8")
        self.assertEqual((r["trimmed_mean"],r["retained_weight"],r["trimmed_weight_each_tail"]),("70/3","3","1/2"))
    def test_replication_oracle(self):
        for rows,t in [([(1,2),(7,3),(8,1)],"1/6"),([(-4,1),(-4,2),(9,3)],"1/6"),([(1,5),(9,3)],"1/4")]:
            expanded=sorted(v for v,w in rows for _ in range(w)); k=int(F(t)*len(expanded))
            self.assertEqual(F(t)*len(expanded),k)
            retained=expanded[k:len(expanded)-k]
            wins=[max(retained[0],min(retained[-1],v)) for v in expanded]
            r=call(rows,t);self.assertEqual(F(r["trimmed_mean"]),F(sum(retained),len(retained)))
            self.assertEqual(F(r["winsorized_mean"]),F(sum(wins),len(wins)))
    def test_scale_permutation_ties(self):
        a=call([(0,1),(10,1),(10,1),(100,1),(999,0)])
        b=call([(100,"3/2"),(10,3),(0,"3/2")])
        for k in ("mean","trimmed_mean","winsorized_mean","median"):self.assertEqual(a[k],b[k])
    def test_zero_and_near_half(self):
        for t in ("0","499999/1000000"):
            r=call([(7,1)],t); self.assertEqual((r["mean"],r["trimmed_mean"],r["winsorized_mean"],r["median"]),("7",)*4)
    def test_exact_signed(self):
        r=call([("-1/3","1/2"),("1/3","1/2")],"1/4")
        self.assertEqual((r["mean"],r["trimmed_mean"],r["winsorized_mean"]),("0","0","0"))
    def test_seeded_integer_replication(self):
        import random
        rng=random.Random(826)
        for _ in range(48):
            rows=[(rng.randrange(-30,31),rng.randrange(1,5)) for i in range(rng.randrange(3,9))]
            expanded=sorted(v for v,w in rows for _ in range(w))
            k=rng.randrange((len(expanded)-1)//2+1)
            t=F(k,len(expanded)); retained=expanded[k:len(expanded)-k]
            r=call(rows,str(t)); wins=[max(retained[0],min(retained[-1],v)) for v in expanded]
            self.assertEqual(F(r["trimmed_mean"]),F(sum(retained),len(retained)))
            self.assertEqual(F(r["winsorized_mean"]),F(sum(wins),len(wins)))
            self.assertEqual(F(r["median"]),expanded[(len(expanded)-1)//2])
    def test_max_rows_and_size(self):
        r=call([(i,1) for i in range(64)],"1/4")
        self.assertEqual((r["trimmed_mean"],r["winsorized_mean"],r["retained_weight"]),("63/2","63/2","32"))
        raw=json.dumps({"trim_each_tail":"0","observations":[{"value":"0","weight":"1"}]}).encode()
        p=subprocess.run([sys.executable,"-B",str(script)],input=raw+b" "*(65536-len(raw)),capture_output=True)
        self.assertEqual(p.returncode,0)
        p=subprocess.run([sys.executable,"-B",str(script)],input=raw+b" "*(65537-len(raw)),capture_output=True)
        self.assertEqual((p.returncode,p.stdout),(2,b""))
    def test_refusals(self):
        for raw in [b'{"trim_each_tail":"1/2","observations":[{"value":"1","weight":"1"}]}',b'{"trim_each_tail":"-1/4","observations":[{"value":"1","weight":"1"}]}',b'{"trim_each_tail":"0","observations":[{"value":"1","weight":"0"}]}',b'{"trim_each_tail":"0","observations":[{"value":"1","weight":"-1"}]}',b'{"trim_each_tail":"0","observations":[{"value":"1/0","weight":"1"}]}',b'{"trim_each_tail":"0","trim_each_tail":"0","observations":[]}',b'{"trim_each_tail":"0","observations":[{"value":1,"weight":"1"}]}']:
            p=subprocess.run([sys.executable,"-B",str(script)],input=raw,capture_output=True)
            self.assertEqual((p.returncode,p.stdout),(2,b""))
if __name__=="__main__":unittest.main()
