"""Independent source-anchored summary and inert CSV truth-table checks."""
from tag_coverage import cover
from tag_coverage_csv import export_csv,verify_csv
import csv,hashlib,io
from fractions import Fraction
from itertools import product
def note(i,body,labels):
    return {"id":"N"+str(i),"text":body,"sha256":hashlib.sha256(body.encode()).hexdigest(),"tags":[{"tag":t,"start":j,"end":j+1,"quote":body[j:j+1]} for j,t in enumerate(labels)]}
def check(a):
    r=cover(a)
    expected={}
    for n in a["notes"]:
        row={}
        for x in n["tags"]:row[x["tag"]]=row.get(x["tag"],0)+1
        expected[n["id"]]=row
    cols=sorted(set().union(*(set(v) for v in expected.values())))
    assert r["columns"]==cols
    for row in r["rows"]:assert row["counts"]==[expected[row["note_id"]].get(t,0) for t in cols]
    assert Fraction(r["summary"]["tagged_note_fraction"])==Fraction(sum(bool(v) for v in expected.values()),len(expected))
    for t in r["tag_summary"]:
        col=[v.get(t["tag"],0) for v in expected.values()]
        assert t["anchor_count"]==sum(col) and Fraction(t["supplied_note_fraction"])==Fraction(sum(x>0 for x in col),len(col))
    s=export_csv(a);assert verify_csv(a,s)
    grid=list(csv.DictReader(io.StringIO(s,newline=""),strict=True))
    actual={(r["note_id"][2:],r["tag"][2:]):int(r["anchor_count"][2:]) for r in grid if r["kind"]=="s:cell"}
    assert actual=={(n,t):values.get(t,0) for n,values in expected.items() for t in cols}
    assert all(not v.startswith(("=","+","-","@")) for row in grid for v in row.values())
    return len(actual)
def main():
    sets=[[],["é"],["e\u0301","é"],["=literal","=literal"],["🐸"]]
    count=0;cells=0
    for A,B,C in product(sets,repeat=3):
        a={"notes":[note(2,"abc",C),note(1,"abc",B),note(0,"abc",A),note(3," ",[]),note(4,"",[])]}
        cells+=check(a);count+=1
    a={"notes":[note(i,"abcd",[("T"+str((i*4+j)%64)).ljust(63,"🐸")+"x" for j in range(4)]) for i in range(64)]}
    cells+=check(a);count+=1
    s=export_csv(a);assert len(s)<=1000000
    try:verify_csv(a,s+"\r\n")
    except ValueError:pass
    else:raise AssertionError("changed CSV accepted")
    print(count,cells,len(s.encode("utf8")),1)
if __name__=="__main__":main()
