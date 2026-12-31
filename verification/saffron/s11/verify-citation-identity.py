"""Synthetic citation identity: explicit first occurrence, not authority."""
import hashlib,json,platform
from pathlib import Path
from citation_order import order
def rec(id,title,year):return dict(id=id,title=title,year=year)
def sec(label,cites):return dict(label=label,citations=cites)
def cite(id,n):return dict(id=id,number=n)
def outsec(label,items):return sec(label,[cite(i,n) for i,n in items])
a=rec("A","Fictional title",2020);b=rec("B","Fictional title",2020);c=rec("C","Unspecified year",None);d=rec("D","Uncited",2024)
records=[a,b,c,d]
cases=[]
def positive(id,records,sections,expected_sections,bib,uncited):
    q=dict(records=records,sections=sections);want=dict(sections=expected_sections,bibliography=[dict(**r,number=i+1) for i,r in enumerate(bib)],uncited_ids=uncited,authority="caller supplied; not externally verified")
    got=order(q);assert got==want
    cases.append(dict(id=id,input=q,expected=want,actual=got,status="PASS"))
sections=[sec("first",["B","A","B"]),sec("second",["C","A"])]
wanted=[outsec("first",[("B",1),("A",2),("B",1)]),outsec("second",[("C",3),("A",2)])]
positive("same-title-distinct-identities",records,sections,wanted,[b,a,c],["D"])
positive("catalog-permutation-does-not-change-cited-order",list(reversed(records)),sections,wanted,[b,a,c],["D"])
positive("section-reversal-renumbers-first-occurrence",records,list(reversed(sections)),[outsec("second",[("C",1),("A",2)]),outsec("first",[("B",3),("A",2),("B",3)])],[c,a,b],["D"])
positive("no-citations-is-not-verification",records,[sec("empty",[])],[sec("empty",[])],[],["A","B","C","D"])
def refuse(id,rs,ss):
    q=dict(records=rs,sections=ss)
    try:order(q)
    except ValueError:cases.append(dict(id=id,input=q,expected="refusal",actual="refusal",status="EXPECTED_REFUSAL"));return
    raise AssertionError(id)
refuse("unknown-source",records,[sec("s",["missing"])])
refuse("duplicate-id",records+[rec("A","Conflicting title",2021)],sections)
refuse("missing-year-field",[dict(id="A",title="Missing year")],[sec("s",["A"])])
refuse("invalid-boolean-year",[rec("A","Fiction",True)],[sec("s",["A"])])
refuse("duplicate-section-label",records,[sec("s",[]),sec("s",["B"])])
assert len({(r["title"],r["year"]) for r in [a,b,c]})==2
print(json.dumps(dict(source_pin="cc78729e3a1dcd5bb3c5c6e78f1748e18c25dcb6",source_sha256=hashlib.sha256(Path("citation_order.py").read_bytes()).hexdigest(),python=platform.python_version(),cases=cases,negative_control="Deduplicating by title/year loses a distinct declared source ID.",limits="All records fictional and supplied. First-occurrence numbering only, not verification of bibliography authenticity, research claims or as-of cutoff."),sort_keys=True,indent=2))
