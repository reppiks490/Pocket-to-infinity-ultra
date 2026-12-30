"""Side-effect free, local-only discovery for the portable runner, browser and MCP."""
from local_search import search


def find(executor,request,recipes=()):
    if type(request) is not dict or "query" not in request or set(request)-{"query","fields","limit"}:
        raise ValueError()
    limit=request.get("limit",8)
    fields=request.get("fields",[])
    if not (type(request["query"]) is str and 0<len(request["query"].strip())<=512
            and type(limit) is int and 1<=limit<=50
            and type(fields) is list and len(fields)<=128
            and all(isinstance(k,str) and 0<len(k)<=80 for k in fields)):
        raise ValueError()
    local={k:dict(route=k,description=r.description,input_schema=r.input_schema,kind=r.kind)
           for k,r in executor.routes.items() if r.kind=="local_compute" and not r.provider_tool}
    for row in recipes:
        steps=row.get("example_arguments",{}).get("steps")
        if (row.get("workflow") is True and row["route"].startswith("workflow.")
            and steps and all(s.get("route") in local and not s["route"].startswith("workflow.") for s in steps)):
            params=row.get("parameters",{"required":["steps"],"bindings":{"steps":[]}})
            local[row["route"]]=dict(route=row["route"],description=row["description"],input_schema={
                "properties":{k:{} for k in params["bindings"]},"required":params["required"]})
    results=search(list(local.values()),request["query"],fields,limit)
    return dict(status="LOCAL_SUGGESTIONS",attempted=False,suggestions=results,
                next_action="Confirm the intended route and review its contract before running." if results else
                            "No close local match. Try a tool name or describe one operation.")

