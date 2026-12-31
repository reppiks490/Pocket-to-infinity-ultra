import hashlib,random,unittest,itertools
from anchored_tag_index import index
def note(i,qs):
    body=" ".join(q for _,q in qs);claims=[];p=0
    for tag,q in qs:
        claims.append({"tag":tag,"start":p,"end":p+len(q),"quote":q});p+=len(q)+1
    return {"id":"N"+str(i),"text":body,"sha256":hashlib.sha256(body.encode()).hexdigest(),"tags":claims}
class Tests(unittest.TestCase):
    def test_independent(self):
        rng=random.Random(111)
        labels=["Algebra","Workshop","🐸","é","e\u0301","Design"]
        for _ in range(128):
            notes=[note(i,[(rng.choice(labels),rng.choice(["abc","🐸","é","literal cue"])) for _ in range(rng.randrange(6))]) for i in range(rng.randrange(1,20))]
            r=index({"notes":notes[::-1]})
            sets={x["id"]:{c["tag"] for c in x["tags"]} for x in notes}
            self.assertEqual(r["anchor_count"],sum(len(x["tags"]) for x in notes))
            self.assertEqual({x["tag"]:x["note_count"] for x in r["tags"]},{t:sum(t in s for s in sets.values()) for t in labels if any(t in s for s in sets.values())})
            expected={(x,y):sorted(n for n,s in sets.items() if {x,y}<=s) for x,y in itertools.combinations(sorted(labels),2)}
            self.assertEqual({(p["left"],p["right"]):p["note_ids"] for p in r["cooccurrences"]},{k:v for k,v in expected.items() if v})
            self.assertEqual(r["untagged_note_ids"],sorted(x for x,s in sets.items() if not s))
            self.assertEqual(r,index({"notes":notes}))
        print("Independent note-set comparisons:",128)
    def test_controls(self):
        a=note(0,[("x","🐸"),("x","🐸"),("y","x")]);r=index({"notes":[a,note(1,[])]})
        self.assertEqual(r["tags"][0]["note_count"],1);self.assertEqual(len(r["tags"][0]["anchors"]),2);self.assertEqual(r["cooccurrences"][0]["note_count"],1)
        self.assertEqual(r["tags"][0]["anchors"][1]["start"],2)
    def test_refusals(self):
        a=note(0,[("x","🐸")]);c=a["tags"][0]
        bad=[None,{},{"notes":[]},{"notes":[a,a]},{"notes":[{**a,"sha256":"0"*64}]},{"notes":[{**a,"tags":[{**c,"quote":"other"}]}]},{"notes":[{**a,"tags":[{**c,"start":True}]}]},{"notes":[{**a,"tags":[c,c]}]},{"notes":[{**a,"tags":[{**c,"tag":" "}]}]}]
        for b in bad:
            with self.assertRaises(ValueError):index(b)
        print("Refusals:",len(bad))
if __name__=="__main__":unittest.main()
