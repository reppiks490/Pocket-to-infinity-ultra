import json,hashlib,platform
from pathlib import Path
from zoneinfo import TZPATH
from planning_ops import timezones
from duration_weighted import coarsen,Refusal
p=Path(__file__).parent
def sha(q):return hashlib.sha256(Path(q).read_bytes()).hexdigest()
zroot=next(Path(x) for x in TZPATH if (Path(x)/"America/Chicago").is_file())
version=(zroot/"tzdata.zi").read_text().splitlines()[0]
assert version.startswith("# version ")
zonehash=sha(zroot/"America/Chicago")
def resolve(local,fold=None):
 a={"local":local,"source_zone":"America/Chicago","target_zone":"UTC"}
 if fold is not None:a["fold"]=fold
 return timezones(a)["utc"].replace("+00:00","Z")
def projection(o):
 s=o["summary"]
 return {"duration":s["duration_seconds"],"covered":s["covered_seconds"],"uncovered":s["uncovered_seconds"],"value_seconds":s["value_seconds"],"mean":s["covered_duration_mean"],"bin_means":[x["covered_duration_mean"] for x in o["bins"]]}
def run(id,local,values,expected_utc,expected):
 utc=[resolve(t,f) for t,f in local];assert utc==expected_utc
 a={"start":utc[0],"end":utc[-1],"target_seconds":3600,"value_semantics":"constant","coverage_policy":"reject","intervals":[{"start":s,"end":e,"value":v} for s,e,v in zip(utc,utc[1:],values)]}
 actual=projection(coarsen(a));assert actual==expected,(actual,expected)
 return {"id":id,"args":{"local_boundaries":local,"values":values,"utc_request":a},"expected":expected,"actual":actual,"expected_utc":expected_utc,"actual_utc":utc,"pass_":True}
rows=[run("fall-fold-preserves-both-hours",[("2024-11-03T01:00:00",0),("2024-11-03T01:00:00",1),("2024-11-03T02:00:00",None)],[3,9],["2024-11-03T06:00:00Z","2024-11-03T07:00:00Z","2024-11-03T08:00:00Z"],{"duration":7200,"covered":7200,"uncovered":0,"value_seconds":"43200","mean":"6","bin_means":["3","9"]}),run("spring-gap-one-elapsed-hour",[("2024-03-10T01:00:00",None),("2024-03-10T03:00:00",None)],[11],["2024-03-10T07:00:00Z","2024-03-10T08:00:00Z"],{"duration":3600,"covered":3600,"uncovered":0,"value_seconds":"39600","mean":"11","bin_means":["11"]})]
for id,wall in [("fold-must-be-explicit","2024-11-03T01:00:00"),("gap-cannot-create-support","2024-03-10T02:00:00")]:
 try:resolve(wall);actual="accepted"
 except ValueError:actual="refused"
 assert actual=="refused";rows.append({"id":id,"args":{"local":wall,"source_zone":"America/Chicago","target_zone":"UTC"},"expected":"refused","actual":actual,"pass_":True})
assert rows[0]["actual_utc"][0]!=rows[0]["actual_utc"][1]
assert rows[1]["actual"]["duration"]!=7200
print(json.dumps({"target_commit":"a95d82db1019157b0c17f49c13caba6b03be8b21","target_sha256":sha(p/"planning_ops.py"),"duration_commit":"8a8a29011ad8ccf7a2057b56410848f941c550c4","duration_sha256":sha(p/"duration_weighted.py"),"python":platform.python_version(),"iana_version":version,"zone_hash":zonehash,"cases":rows,"passed":len(rows),"scope":"Actual isolated composition of explicit UTC duration support. Synthetic declared constant values, no data acquisition or native registration. No future zone assumptions."},indent=2))
