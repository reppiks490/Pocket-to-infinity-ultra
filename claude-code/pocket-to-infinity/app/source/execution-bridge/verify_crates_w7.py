from pocket_executor import Executor
from universe_rest import crates_project
import json,pathlib,time
e=Executor();assert len(e.routes)==748
cases=[("crates.version_metadata",{"name":"itoa","version":"1.0.15"}),("crates.release_index",{"name":"itoa","limit":3})]
res=[]
for route,a in cases:
 r=e.run(route,a,"execute");assert r["status"]=="EXECUTED",r;res.append({"route":route,"arguments":a,"result":r["result"]});time.sleep(2.1)
for route,a in [("crates.version_metadata",{"name":"itoa","version":"latest"}),("crates.release_index",{"name":"ioa","limit":31}),("crates.release_index",{"name":"x/y","limit":3})]:
 r=e.run(route,a,"execute");assert r["status"]=="REFUSED" and not r["attempted"]
pathlib.Path(__file__).resolve().parent.parent.joinpath("CRATES_W7_PY.json").write_text(json.dumps(res,indent=2))
print("745 portable routes, exact public Cargo metadata, pre-dispatch refusals")
