import json, random, unittest
from literal_record_reconcile import reconcile
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))
class Tests(unittest.TestCase):
    def test_random(self):
        rng=random.Random(521)
        vals=[None,False,True,0,1,"","0","é","e\u0301","🐸",-9007199254740991]
        n=0
        for _ in range(128):
            keys=["a","b","🧪","__proto__","é","e\u0301","empty"]
            l={k:rng.choice(vals) for k in keys if rng.randrange(2)}
            r={k:rng.choice(vals) for k in keys if rng.randrange(2)}
            actual=reconcile({"left":l,"right":r})
            recovered_l={};recovered_r={}
            expected={}
            for f in actual["fields"]:
                k=f["field"]
                if f["left"]["present"]:recovered_l[k]=f["left"]["value"]
                if f["right"]["present"]:recovered_r[k]=f["right"]["value"]
                if k in l and k in r:
                    same=canonical(l[k])==canonical(r[k])
                    self.assertEqual(f["status"],"agreed" if same else "conflict")
                    if same:expected[k]=l[k]
                elif k in l: self.assertEqual(f["status"],"left_only");expected[k]=l[k]
                else:self.assertEqual(f["status"],"right_only");expected[k]=r[k]
                n+=1
            self.assertEqual(canonical(recovered_l),canonical(l));self.assertEqual(canonical(recovered_r),canonical(r))
            self.assertEqual(canonical(actual["uncontested"]),canonical(expected))
            self.assertEqual(sum(actual["counts"].values()),len(set(l)|set(r)))
        print("Independent field checks:",n)
    def test_boundaries(self):
        r=reconcile({"left":{"a":False,"b":None,"e":""},"right":{"a":0,"c":0,"e":""}})
        self.assertEqual(r["counts"],{"agreed":1,"left_only":1,"right_only":1,"conflict":1})
        self.assertEqual(canonical(r["uncontested"]),canonical({"b":None,"c":0,"e":""}))
        self.assertFalse(r["complete"])
        self.assertEqual(reconcile({"left":{},"right":{}})["fields"],[])
    def test_refusals(self):
        malformed=[None,{},{"left":[],"right":{}},{"left":{},"right":{"":0}},{"left":{"a":1.0},"right":{}},{"left":{"a":2**53},"right":{}},{"left":{"a":[]}, "right":{}},{"left":{"a":"\ud800"}, "right":{}},{"left":{"a":"x"*1025}, "right":{}},{"left":{str(i):0 for i in range(129)}, "right":{}}]
        for a in malformed:
            with self.assertRaises(ValueError):reconcile(a)
        print("Refusals:",len(malformed))
if __name__=="__main__":unittest.main()
