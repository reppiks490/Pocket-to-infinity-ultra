from pocket_executor import Executor
import json,pathlib
e=Executor();assert len(e.routes)==745
route="datagov.catalog_keywords";a={"size":3,"min_count":100}
r=e.run(route,a,"execute");assert r["status"]=="EXECUTED",r
for b in [{"size":0,"min_count":100},{"size":3,"min_count":0},{"size":3,"min_count":100,"url":"x"}]:
 x=e.run(route,b,"execute");assert x["status"]=="REFUSED" and not x["attempted"],x
pathlib.Path(__file__).resolve().parent.parent.joinpath("DATAGOV_W7_PY.json").write_text(json.dumps({"arguments":a,"result":r["result"],"route_count":745},indent=2))
print("745 portable routes, actual Data.gov public result and three pre-dispatch refusals")
