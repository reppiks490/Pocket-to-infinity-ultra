import hashlib,unittest
from tag_coverage import cover
def note(n,body,tags):return {"id":n,"text":body,"sha256":hashlib.sha256(body.encode()).hexdigest(),"tags":[{"tag":tag,"start":s,"end":e,"quote":body[s:e]} for tag,s,e in tags]}
class TagCoverageTest(unittest.TestCase):
    def test_mixed(self):
        a={"notes":[note("C","  ",[]),note("B","abc",[]),note("A","cafe\u0301 🐸", [("topic",0,4),("topic",6,7),("Topic",0,4)]),note("D","",[])]}
        r=cover(a)
        self.assertEqual(r["columns"],["Topic","topic"])
        self.assertEqual([(n["note_id"],n["body_state"],n["counts"]) for n in r["rows"]],[("A","text",[1,2]),("B","text",[0,0]),("C","whitespace",[0,0]),("D","empty",[0,0])])
        self.assertEqual(r["summary"],{"notes":4,"tagged_notes":1,"untagged_notes":3,"empty_notes":1,"whitespace_notes":1,"text_notes":2,"tagged_note_fraction":"1/4","anchors":3})
        self.assertEqual(r["tag_summary"],[{"tag":"Topic","notes_with_anchor":1,"anchor_count":1,"notes_without_anchor":3,"supplied_note_fraction":"1/4"},{"tag":"topic","notes_with_anchor":1,"anchor_count":2,"notes_without_anchor":3,"supplied_note_fraction":"1/4"}])
    def test_max_and_zero(self):
        notes=[note("N"+str(i).zfill(2),"abcd",[(f"T{(i*4+j)%64:02}",j,j+1) for j in range(4)]) for i in range(64)]
        r=cover({"notes":notes})
        self.assertEqual((len(r["columns"]),len(r["rows"]),r["summary"]["anchors"]),(64,64,256))
        for i,row in enumerate(r["rows"]):self.assertEqual(row["counts"],[int(j in {((i*4+k)%64) for k in range(4)}) for j in range(64)])
        self.assertTrue(all(t["notes_with_anchor"]==4 and t["anchor_count"]==4 for t in r["tag_summary"]))
        self.assertEqual(cover({"notes":[note("A","",[])]})["rows"][0]["counts"],[])
    def test_refusal(self):
        bad=note("A","abc",[("a",0,1)]);bad["tags"][0]["quote"]="b"
        with self.assertRaises(ValueError):cover({"notes":[bad]})
        with self.assertRaises(ValueError):cover({"notes":[note("A","x",[]),note("A","y",[])]})
        bad=note("A","abc",[]);bad["sha256"]="0"*64
        with self.assertRaises(ValueError):cover({"notes":[bad]})
if __name__=="__main__":unittest.main()
