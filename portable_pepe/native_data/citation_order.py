"""Number caller-supplied bibliography records by explicit first occurrence."""
import json,sys
def s(x,limit):
    if type(x) is not str or not 1<=len(x)<=limit or not x.strip():raise ValueError()
    x.encode("utf-8","strict");return x
def order(a):
    if type(a) is not dict or set(a)!={"records","sections"}:raise ValueError()
    records,sections=a["records"],a["sections"]
    if type(records) is not list or not 1<=len(records)<=256 or type(sections) is not list or not 1<=len(sections)<=128:raise ValueError()
    lookup={}
    for r in records:
        if type(r) is not dict or set(r)!={"id","title","year"}:raise ValueError()
        i=s(r["id"],128);s(r["title"],512)
        if i in lookup or (r["year"] is not None and (type(r["year"]) is not int or not 1<=r["year"]<=9999)):raise ValueError()
        lookup[i]=r
    nums={};seen=set();out=[];total=0
    for sec in sections:
        if type(sec) is not dict or set(sec)!={"label","citations"}:raise ValueError()
        label=s(sec["label"],128);cites=sec["citations"]
        if label in seen or type(cites) is not list or len(cites)>128:raise ValueError()
        seen.add(label);total+=len(cites)
        if total>4096:raise ValueError()
        values=[]
        for i in cites:
            s(i,128)
            if i not in lookup:raise ValueError()
            if i not in nums:nums[i]=len(nums)+1
            values.append({"id":i,"number":nums[i]})
        out.append({"label":label,"citations":values})
    return {"sections":out,"bibliography":[{**lookup[i],"number":n} for i,n in nums.items()],"uncited_ids":[i for i in lookup if i not in nums],"authority":"caller supplied; not externally verified"}
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError()
        d[k]=v
    return d
def main():
    try:
        raw=sys.stdin.buffer.read(1048577)
        if len(raw)>1048576:raise ValueError()
        print(json.dumps(order(json.loads(raw.decode("utf-8","strict"),object_pairs_hook=unique)),ensure_ascii=True,separators=(",",":")))
    except (ValueError,TypeError,UnicodeError,OverflowError,RecursionError):return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
