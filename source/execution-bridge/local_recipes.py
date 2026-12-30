"""Named workflow inputs. Only shipped local steps and declared literal slots may be changed."""
from copy import deepcopy
import json
from pathlib import Path
from pocket_executor import canonical, digest, Refused, MAX_INPUT


def require(test):
    if not test:
        raise Refused("Use the named workflow's declared inputs. Inspect its contract before running.")


def recipes():
    source=Path(__file__).resolve().parents[1]
    path=source/"portable"/"recipes.json"
    if not path.is_file() and (source/"remote-registry.json.gz").is_file():
        path=source.parent/"recipes.json"
    if not path.is_file():
        return []
    return json.loads(path.read_bytes())


def _literal(value,depth=0):
    if depth>24:
        return False
    if type(value) is dict:
        return "$ref" not in value and all(_literal(v,depth+1) for v in value.values())
    if type(value) is list:
        return all(_literal(v,depth+1) for v in value)
    return value is None or type(value) in (str,bool,float,int)


def _record(executor,name,available=None):
    require(isinstance(name,str) and name.startswith("workflow."))
    found=[r for r in (available if available is not None else recipes()) if r["route"]==name]
    require(len(found)==1 and found[0]["workflow"] is True)
    row=found[0]
    steps=row["example_arguments"]["steps"]
    require(1<=len(steps)<=16 and len({s["id"] for s in steps})==len(steps))
    for s in steps:
        binding=executor.routes.get(s["route"])
        require(binding and binding.kind=="local_compute" and not binding.provider_tool)
    return row


def describe(executor,name,available=None):
    row=_record(executor,name,available)
    steps={s["id"]:s for s in row["example_arguments"]["steps"]}
    params=row["parameters"]
    fields={}
    example={}
    for key,paths in params["bindings"].items():
        for path in paths:
            ident,arg=path.split(".",1)
            step=steps[ident]
            value=step["arguments"][arg]
            require(_literal(value) and (key not in example or canonical(example[key])==canonical(value)))
            example[key]=value
            schema=executor.routes[step["route"]].input_schema or {}
            definition=schema.get("properties",{}).get(arg)
            fields[key]=definition or {"type":{int:"integer",float:"number",str:"string",list:"array",dict:"object",bool:"boolean"}[type(value)]}
    require(set(params["required"])<=fields.keys())
    return dict(route=name,workflow=True,description=row["description"],kind="local_workflow",
                steps=[{"id":k,"route":v["route"]} for k,v in steps.items()],
                template_sha256=digest(row),input_schema=dict(type="object",properties=fields,
                       required=params["required"],additionalProperties=False),example_arguments=example,
                defaults={k:v for k,v in example.items() if k not in params["required"]})


def bind(executor,name,inputs,available=None):
    """Also accept the legacy expanded form, preserving the reviewed graph."""
    row=_record(executor,name,available)
    require(type(inputs) is dict and len(canonical(inputs))<=MAX_INPUT)
    steps=deepcopy(row["example_arguments"]["steps"])
    params=row["parameters"]
    by_id={s["id"]:s["arguments"] for s in steps}
    expanded="steps" in inputs and type(inputs["steps"]) is list
    if expanded:
        actual=inputs["steps"]
        require(set(inputs)=={"steps"} and len(actual)==len(steps))
        for supplied,template in zip(actual,steps):
            require(type(supplied) is dict and set(supplied)==set(template)
                    and supplied["route"]==template["route"] and supplied["id"]==template["id"]
                    and type(supplied["arguments"]) is dict and supplied["arguments"].keys()==template["arguments"].keys())
        named={s["id"]:s["arguments"] for s in actual}
        values={}
        for key,paths in params["bindings"].items():
            for path in paths:
                i,k=path.split(".",1)
                x=named[i][k]
                require(key not in values or canonical(x)==canonical(values[key]))
                values[key]=x
    else:
        values=inputs
    require(set(params["required"])<=values.keys()<=params["bindings"].keys() and _literal(values))
    for key,x in values.items():
        for path in params["bindings"][key]:
            ident,arg=path.split(".",1)
            require(_literal(by_id[ident][arg]))
            by_id[ident][arg]=x
    if expanded:
        require(canonical(steps)==canonical(actual))
    return steps

