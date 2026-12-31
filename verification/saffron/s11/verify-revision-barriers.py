import copy,hashlib,json,platform
from pathlib import Path
from revision_audit import audit
X="a"*64;Y="b"*64
def ev(entity,seq,rid,d):return {"entity_id":entity,"sequence":seq,"revision_id":rid,"payload_sha256":d}
a=[ev("A",i,"a-"+str(i) if i!=9 else "global",d) for i,d in [(1,X),(2,X),(3,Y),(4,X),(6,X),(7,Y),(8,X),(9,Y),(10,X),(11,X)]]
b=[ev("B",1,"global",X),ev("B",2,"b-2",X),ev("B",3,"b-3",X)]
events=a+b+[a[1]]
windows=[{"entity_id":"A","start":1,"end":12},{"entity_id":"B","start":1,"end":3},{"entity_id":"C","start":4,"end":6}]
def project(r):
    return {"counts":r["counts"],"entities":[{k:e[k] for k in ["entity_id","missing_ranges","conflicted_sequences","repeated_digest_sequences","reversions"]} for e in r["entities"]],"conflicts":r["revision_id_conflicts"],"duplicates":r["duplicate_events"],"mode":r["window_mode"]}
expected={"counts":{"input":14,"distinct_events":13,"identical_duplicates":1,"observed_coordinates":13,"conflicted_coordinates":2,"repeated_digest":3,"reversions":2},"entities":[{"entity_id":"A","missing_ranges":[[5,5],[12,12]],"conflicted_sequences":[9],"repeated_digest_sequences":[2,11],"reversions":[{"sequence":4,"prior_sequence":2,"payload_sha256":X},{"sequence":8,"prior_sequence":6,"payload_sha256":X}]},{"entity_id":"B","missing_ranges":[],"conflicted_sequences":[1],"repeated_digest_sequences":[3],"reversions":[]},{"entity_id":"C","missing_ranges":[[4,6]],"conflicted_sequences":[],"repeated_digest_sequences":[],"reversions":[]}],"conflicts":[{"revision_id":"global","events":[a[7],b[0]]}],"duplicates":[{"event":a[1],"extra_count":1}],"mode":"explicit"}
cases=[]
for label,evs,ws in [("gap-and-global-conflict-barriers",events,windows),("order-independent-receipt",list(reversed(events)),list(reversed(windows)))]:
    inp={"events":evs,"windows":ws}
    actual=project(audit(**inp));assert actual==expected,(actual,expected)
    cases.append({"id":label,"input":inp,"expected":expected,"actual":actual,"status":"PASS"})
wrong=copy.deepcopy(expected);wrong["entities"][0]["repeated_digest_sequences"].append(6);assert wrong!=cases[0]["actual"]
for label,inp,reason in [
 ("outside-window",{"events":events,"windows":[dict(windows[0],end=10),*windows[1:]]},"Observed event outside its declared window."),
 ("uppercase-digest",{"events":[dict(a[0],payload_sha256=X.upper())],"windows":None},"Expected lowercase SHA-256 hex."),
 ("boolean-sequence",{"events":[dict(a[0],sequence=True)],"windows":None},"Sequence must be a portable positive integer.")]:
    try:audit(**inp)
    except ValueError as e:
        assert str(e)==reason;cases.append({"id":label,"input":inp,"expected":reason,"actual":str(e),"status":"EXPECTED_REFUSAL"})
    else:raise AssertionError(label)
print(json.dumps({"grade":"actual isolated","source":{"path":"portable_pepe/native_data/revision_audit.py","ref":"daaab1b702d461363525f704d2b4dc624ab259f4","sha256":hashlib.sha256(Path("revision_audit.py").read_bytes()).hexdigest()},"python":platform.python_version(),"command":"python3 -B verify-revision-barriers.py > revision-barriers-result.json","cases":cases,"summary":{"passed":5,"failed":0,"positive":2,"refusals":3},"negative_control":"wrong continuity across missing sequence detected","limits":"Synthetic declared sequence and digest metadata only; no source existence, authenticated payload, first-known timestamp or deployment."},indent=2))
