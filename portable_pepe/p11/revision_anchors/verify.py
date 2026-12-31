import hashlib,json,random
from revision_anchors import reconcile
rng=random.Random(702);pos=neg=0
for _ in range(180):
    p="original [😀é] notes";q="😀é";s=p.index(q);c="".join(rng.choice(["a","😀","é","😀é"," "]) for j in range(15))
    r=reconcile({"previous":p,"current":c,"previous_sha256":hashlib.sha256(p.encode()).hexdigest(),"anchors":[{"id":"A","start":s,"end":s+len(q),"quote":q}]})["anchors"][0]
    hits=[j for j in range(len(c)) if c[j:j+len(q)]==q]
    assert r["occurrence_count"]==len(hits) and r["first_16_occurrences"]==hits[:16] and r["current_candidate_start"]==(hits[0] if len(hits)==1 else None)
    pos+=1
p="aaaa";a={"previous":p,"current":p,"previous_sha256":hashlib.sha256(p.encode()).hexdigest(),"anchors":[{"id":"A","start":1,"end":3,"quote":"aa"}]}
r=reconcile(a)["anchors"][0];assert r["occurrence_count"]==3 and r["current_candidate_start"]==1;pos+=1
for bad in [dict(a,previous_sha256="0"*64),dict(a,anchors=[dict(a["anchors"][0],quote="ab")]),dict(a,anchors=[dict(a["anchors"][0],start=True)]),dict(a,anchors=a["anchors"]*2),dict(a,current=1),dict(a,anchors=[dict(a["anchors"][0],end=9)])]:
    try:reconcile(bad)
    except ValueError:neg+=1
    else:raise AssertionError
print(json.dumps({"positive":pos,"refusals":neg,"seed":702}))
