"""Separate local oracle for literal tags and original logical booklet placement."""
from anchored_tag_index import index
from booklet_sheet_plan import plan
import csv,hashlib,io
from itertools import product
def fail(f,a):
    try:f(a)
    except ValueError:return
    raise AssertionError("invalid input accepted")
def tags():
    labels=["A","B","é","e\u0301"]
    subsets=[{labels[i] for i in range(4) if mask&(1<<i)} for mask in range(16)]
    def note(i,tags):
        body="🐸 α beta"
        return {"id":"N"+str(i),"text":body,"sha256":hashlib.sha256(body.encode()).hexdigest(),"tags":[{"tag":t,"start":0,"end":1,"quote":"🐸"} for t in sorted(tags)]}
    c=0
    for left,right in product(subsets,repeat=2):
        rows=[note(0,left),note(1,right)]
        r=index({"notes":rows[::-1]})
        tab={t:sum(t in x for x in (left,right)) for t in left|right}
        assert {x["tag"]:x["note_count"] for x in r["tags"]}==tab
        got={(x["left"],x["right"]):set(x["note_ids"]) for x in r["cooccurrences"]}
        expected={}
        for a in labels:
            for b in labels:
                if a>=b:continue
                ids={"N"+str(i) for i,s in enumerate((left,right)) if a in s and b in s}
                if ids:expected[a,b]=ids
        assert got==expected
        for tag in r["tags"]:
            for anchor in tag["anchors"]:assert anchor["quote"]=="🐸" and anchor["start"]==0 and anchor["end"]==1
        assert r["anchor_count"]==len(left)+len(right);c+=1
    a=note(2,{"A"});a["tags"][0]["end"]=2
    fail(index,{"notes":[a]})
    return c,1
def sheets():
    c=0
    for count in range(1,257):
        r=plan({"title":"Original & plan 🐸","pages":count})
        padded=r["padded_pages"];assert padded>=count and padded%4==0 and padded-count<=3
        seen=[]
        for sheet in r["sheets"]:
            i=sheet["sheet"]-1
            # Match the known saddle-fold complementary page rule using logical padded slots.
            slots=[sheet[x] for x in ("front_left","front_right","back_left","back_right")]
            filled=[padded-i*2,i*2+1,i*2+2,padded-i*2-1]
            for v,p in zip(slots,filled):
                assert v==(p if p<=count else None)
                if v is not None:seen.append(v)
            assert filled[0]+filled[1]==filled[2]+filled[3]==padded+1
        assert sorted(seen)==list(range(1,count+1))
        rows=list(csv.DictReader(io.StringIO(r["csv"])))
        assert len(rows)==padded//4 and int(rows[-1]["sheet"])==padded//4
        assert r["html_sha256"]==hashlib.sha256(r["html"].encode()).hexdigest()
        c+=1
    fail(plan,{"title":"Original","pages":257})
    return c,1
if __name__=="__main__":
    for name,f in [("literal_tag_sets",tags),("booklet_pages",sheets)]:print(name,*f())
