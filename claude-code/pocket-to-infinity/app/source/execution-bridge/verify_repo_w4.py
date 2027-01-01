import json,pathlib
from pocket_executor import Executor
e=Executor();assert len(e.routes)==735
cases=json.loads((pathlib.Path(__file__).parent.parent/"galaxy/examples.json").read_text())
results=[]
for route in ("github.languages","github.topics","github.license_metadata","github.release_by_tag"):
 a=cases[route];r=e.run(route,a,"execute");assert r["status"]=="EXECUTED",r
 results.append({"route":route,"arguments":a,"result":r["result"]})
for route,a in [("github.languages",{"repo":"foo"}),("github.topics",{"repo":"pallets/flask","extra":True}),("github.release_by_tag",{"repo":"pallets/flask","tag":"bad/tag"})]:
 r=e.run(route,a,"execute");assert r["status"]=="REFUSED" and not r["attempted"],r
pathlib.Path(__file__).parent.parent.joinpath("W4_REPO_PYTHON_PROOF.json").write_text(json.dumps(results,indent=2))
print("735 routes, four real public reads, three refused inputs")
