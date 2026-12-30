"""Prove reconciliation, inventory admission and one real native-W08 round trip."""
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from ultra.portable import Portable,W08
from ultra.common import require
from orbit.catalog import Catalog,validate
from orbit.flow import Runner


def check(path,node=None):
    p=Portable(path,node)
    c=Catalog(p)
    portable=[k for k,d in c.entries.items() if d["engine"]=="portable"]
    colliding=sorted(n for n in p.routes if n in c.names)
    require(len(portable)==1089 and len(colliding)==4 and len(c.entries)==1353+len(c.lab_routes))
    require(not c.lab_routes.intersection(p.routes))
    require(not any(n in c.entries for n,r in p.routes.items() if r["kind"]=="public_read"))
    for name in portable:
        validate(c.schemas[name],c.examples.get(name,{}))
    runner=Runner(c)
    f=json.loads((ROOT/"examples/orbit-portable.json").read_text())
    plan=runner.plan(f)
    o=runner.run(f,plan["plan_sha256"],"production")
    require(o["status"]=="EXECUTED" and o["result"]["delivery_schedule"]==[5,0,7,0])
    require(o["result"]["total_cost"]==9*2+2*4)
    require(o["result"]["demand_minus_deliveries"]==[0,0,-4,4])
    require(runner.run(f,plan["plan_sha256"],"production")["replayed"])
    return dict(inventory=c.counts(),portable_sha256=W08,shared_names=colliding,
                portable_examples_admitted=len(portable),runtime_only_schemas=sum(
                    bool(c.schemas[n].get("x-runtime-check")) for n in portable),
                execution=o,external_calls=0)


if __name__=="__main__":
    print(json.dumps(check(*map(Path,sys.argv[1:])),indent=2))
