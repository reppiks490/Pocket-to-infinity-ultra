"""AQ05 V3-A fixed BIBD study handoff to bounded exact capacitated assignment."""
import collections,hashlib,itertools,json,re,sys
DESIGN_SOURCE="# AQ05 V2 resolvable incomplete block design\n\"\"\"Ordinary synthetic materials/classroom design via prime-order affine planes.\"\"\"\nimport argparse\nimport collections\nimport csv\nimport hashlib\nimport itertools\nimport json\nimport re\nimport sys\nPRIMES={2,3,5,7,11,13}\nLABEL=re.compile(r'[A-Za-z0-9][A-Za-z0-9_. -]{0,47}\\Z')\ndef require(ok,code):\n    if not ok:raise ValueError(code)\ndef unique(pairs):\n    d={}\n    for k,v in pairs:\n        require(k not in d,'duplicate_json_key')\n        d[k]=v\n    return d\ndef bad(_):raise ValueError('nonfinite_json')\ndef generate(req):\n    require(isinstance(req,dict) and set(req) <= {'order','treatments','seed'},'unknown_keys')\n    p=req.get('order'); require(type(p) is int and p in PRIMES,'unsupported_prime_order')\n    names=req.get('treatments')\n    require(isinstance(names,list) and len(names)==p*p,'requires_order_squared_treatments')\n    require(all(isinstance(v,str) and LABEL.fullmatch(v) and v==v.strip() for v in names),'invalid_label')\n    require(len(set(names))==len(names),'duplicate_labels')\n    seed=req.get('seed','')\n    require(isinstance(seed,str) and len(seed)<=128 and seed.isascii(),'invalid_seed')\n    def order(items,domain):\n        if not seed:return list(items)\n        return sorted(items,key=lambda i:(hashlib.sha256(seed.encode()+b'\\0'+domain.encode()+b'\\0'+str(i).encode()).digest(),i))\n    # Points (x,y) over Z/pZ: a finite affine plane since p is prime.\n    # Vertical lines x=b and all slope/intercept lines y=m*x+b.\n    # Each direction is a parallel class partitioning all p^2 points.\n    point_order=order(range(p*p),'labels')\n    label=lambda x,y:names[point_order[x*p+y]]\n    blocks=[]\n    for direction in order(range(p+1),'directions'):\n        cid=f'C{direction+1:02d}'\n        for intercept in order(range(p),f'blocks-{direction}'):\n            members=([label(intercept,y) for y in range(p)] if direction==p else\n                     [label(x,(direction*x+intercept)%p) for x in range(p)])\n            blocks.append({'parallel_class_id':cid,'block_id':f'{cid}-B{intercept+1:02d}','treatments':members})\n    # Count generated membership, not merely the theoretical parameters.\n    reps=collections.Counter()\n    pairs=collections.Counter()\n    byclass=collections.defaultdict(list)\n    for b in blocks:\n        row=b['treatments']\n        require(len(row)==p and len(set(row))==p,'internal_block_invariant')\n        reps.update(row)\n        pairs.update(frozenset(pair) for pair in itertools.combinations(row,2))\n        byclass[b['parallel_class_id']].append(row)\n    classes=[]\n    for cid,rows in sorted(byclass.items()):\n        partition=(len(rows)==p and collections.Counter(itertools.chain.from_iterable(rows))=={t:1 for t in names})\n        classes.append({'parallel_class_id':cid,'block_count':len(rows),'partition':partition})\n    total_pairs=p*p*(p*p-1)//2\n    missing=total_pairs-len(pairs)\n    repeated=sum(n-1 for n in pairs.values())\n    allclasses=len(classes)==p+1 and all(x['partition'] for x in classes)\n    balanced=(missing==0 and repeated==0 and allclasses and len(blocks)==p*(p+1) and reps=={t:p+1 for t in names})\n    require(balanced,'internal_balance_invariant')\n    return {'schema':'aq05.affine-bibd.v1','order':p,'seed':seed,'treatments':names,\n            'parameters':{'v':p*p,'b':p*(p+1),'r':p+1,'k':p,'lambda':1},\n            'blocks':blocks,'diagnostics':{'balanced':balanced,'all_parallel_classes_partition':allclasses,\n              'distinct_pairs':len(pairs),'missing_pairs':missing,'repeated_pairs':repeated,\n              'treatment_replications':dict(reps),'parallel_classes':classes}}\ndef main():\n    parser=argparse.ArgumentParser(description=__doc__)\n    parser.add_argument('--csv',action='store_true')\n    args=parser.parse_args()\n    try:\n        raw=sys.stdin.buffer.read(65537)\n        require(len(raw)<=65536,'input_limit')\n        result=generate(json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=bad))\n    except (ValueError,UnicodeError,RecursionError) as exc:\n        print('refused: '+str(exc),file=sys.stderr);return 2\n    if args.csv:\n        w=csv.writer(sys.stdout,lineterminator='\\n')\n        w.writerow(['parallel_class_id','block_id']+[f'member_{i+1}' for i in range(result['order'])])\n        w.writerows([b['parallel_class_id'],b['block_id'],*b['treatments']] for b in result['blocks'])\n    else:\n        print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))\n    return 0\nif __name__=='__main__':sys.exit(main())\n"
SOLVER_SOURCE="\"\"\"Exact bounded synthetic unit-demand assignment with integer resource capacities.\"\"\"\nimport functools,json,sys\nMAX_BYTES=262144\ndef invalid(_=None):raise ValueError(\"invalid_request\")\ndef unique(pairs):\n    d={}\n    for k,v in pairs:\n        if k in d:invalid()\n        d[k]=v\n    return d\ndef solve(req):\n    if type(req) is not dict or set(req)!={\"costs\",\"capacities\"}:invalid()\n    a,c=req[\"costs\"],req[\"capacities\"]\n    if type(c) is not list or not 1<=len(c)<=8 or any(type(v) is not int or not 0<=v<=12 for v in c) or sum(c)>16:invalid()\n    if type(a) is not list or not 1<=len(a)<=12:invalid()\n    n,m=len(a),len(c)\n    masks=[]\n    for row in a:\n        if type(row) is not list or len(row)!=m:invalid()\n        mask=0\n        for j,v in enumerate(row):\n            if v is not None:\n                if type(v) is not int or not -10**9<=v<=10**9:invalid()\n                mask|=1<<j\n        masks.append(mask)\n    @functools.lru_cache(None)\n    def best(i,remaining):\n        if i==n:return 0\n        ans=None\n        for j,v in enumerate(a[i]):\n            if v is None or not remaining[j]:continue\n            q=remaining[:j]+(remaining[j]-1,)+remaining[j+1:]\n            tail=best(i+1,q)\n            if tail is not None:\n                value=v+tail\n                if ans is None or value<ans:ans=value\n        return ans\n    rem=tuple(c);cost=best(0,rem)\n    if cost is None:\n        # Unit-demand rows admit a feasible b-matching iff each row subset\n        # has at least its cardinality in neighboring total capacity.\n        unions=[0]*(1<<n)\n        for subset in range(1,1<<n):\n            bit=subset&-subset\n            u=unions[subset^bit]|masks[bit.bit_length()-1];unions[subset]=u\n            cols=[j for j in range(m) if u&(1<<j)]\n            cap=sum(c[j] for j in cols);size=subset.bit_count()\n            if cap<size:\n                return {\"status\":\"infeasible\",\"witness\":{\"rows\":[i for i in range(n) if subset&(1<<i)],\"neighbor_columns\":cols,\"neighbor_capacity\":cap,\"deficiency\":size-cap}}\n        raise AssertionError(\"generalized Hall witness missing\")\n    columns=[]\n    for i in range(n):\n        for j,v in enumerate(a[i]):\n            if v is None or not rem[j]:continue\n            q=rem[:j]+(rem[j]-1,)+rem[j+1:]\n            tail=best(i+1,q)\n            if tail is not None and v+tail==best(i,rem):\n                columns.append(j);rem=q;break\n        else:raise AssertionError(\"reconstruction failed\")\n    return {\"status\":\"optimal\",\"cost\":cost,\"columns\":columns,\"used_capacities\":[c[j]-rem[j] for j in range(m)],\"remaining_capacities\":list(rem)}\ndef main():\n    try:\n        raw=sys.stdin.buffer.read(MAX_BYTES+1)\n        if len(raw)>MAX_BYTES:invalid()\n        req=json.loads(raw.decode(\"utf-8\"),object_pairs_hook=unique,parse_constant=invalid)\n        print(json.dumps(solve(req),separators=(\",\",\":\")));return 0\n    except (ValueError,TypeError,UnicodeError,RecursionError):\n        print('{\"error\":\"invalid_request\"}');return 2\nif __name__==\"__main__\":sys.exit(main())\n"
DESIGN_SHA="41bd285fff9c8a50e9b8b77d8aa861eca7ee6e783eefbc39a047541a3c21cd42"
SOLVER_SHA="26ff49db4f84e6a7097d4cf1515c4ecd5fc441576368d9af21df90f377b28123"
MAX_BYTES=262144
RESOURCE=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,47}")
def require(ok):
    if not ok:raise ValueError("invalid_request")
def bad(_=None):raise ValueError("invalid_request")
def unique(pairs):
    obj={}
    for k,v in pairs:
        require(k not in obj);obj[k]=v
    return obj
# Fixed reviewed originals, byte exact and hash-checked; no caller code.
require(hashlib.sha256(DESIGN_SOURCE.encode()).hexdigest()==DESIGN_SHA)
require(hashlib.sha256(SOLVER_SOURCE.encode()).hexdigest()==SOLVER_SHA)
_design={"__name__":"aq05_pinned"}
_solver={"__name__":"aq06_pinned"}
exec(compile(DESIGN_SOURCE,"aq05_pinned.py","exec"),_design)
exec(compile(SOLVER_SOURCE,"aq06_pinned.py","exec"),_solver)
def measure(rows,names,p):
    reps=collections.Counter(t for r in rows for t in r["treatments"])
    pairs=collections.Counter(tuple(sorted(z)) for r in rows for z in itertools.combinations(r["treatments"],2))
    byclass={}
    for r in rows:byclass.setdefault(r["parallel_class_id"],[]).extend(r["treatments"])
    partitions=all(collections.Counter(v)=={t:1 for t in names} for v in byclass.values()) and len(byclass)==p+1
    expected=len(names)*(len(names)-1)//2
    return {"block_count":len(rows),"treatment_replications":{t:reps[t] for t in sorted(names)},"distinct_pairs":len(pairs),
            "missing_pairs":expected-len(pairs),"repeated_pairs":sum(v-1 for v in pairs.values()),
            "parallel_classes_partition":partitions,"balanced":len(rows)==p*(p+1) and reps=={t:p+1 for t in names} and len(pairs)==expected and all(v==1 for v in pairs.values()) and partitions}
def build(req):
    require(type(req) is dict and set(req)=={"design","resources"})
    require(type(req["design"]) is dict and type(req["design"].get("order")) is int and req["design"]["order"] in (2,3))
    design=_design["generate"](req["design"])
    p=design["order"];blocks=design["blocks"];names=design["treatments"]
    resources=req["resources"];require(type(resources) is list and 1<=len(resources)<=8)
    seen=set();blockids={b["block_id"] for b in blocks}
    for r in resources:
        require(type(r) is dict and set(r)=={"id","block_quota","treatment_limit","costs"})
        rid=r["id"];require(type(rid) is str and RESOURCE.fullmatch(rid) and rid not in seen);seen.add(rid)
        require(type(r["block_quota"]) is int and 0<=r["block_quota"]<=12)
        require(type(r["treatment_limit"]) is int and 0<=r["treatment_limit"]<=169)
        costs=r["costs"];require(type(costs) is dict and set(costs)==blockids)
        require(all(v is None or type(v) is int and -10**9<=v<=10**9 for v in costs.values()))
    capacities=[r["block_quota"] for r in resources];require(sum(capacities)<=16)
    costs=[[r["costs"][b["block_id"]] if r["treatment_limit"]>=len(b["treatments"]) else None for r in resources] for b in blocks]
    request={"costs":costs,"capacities":capacities}
    solved=_solver["solve"](request)
    before=measure(blocks,names,p);require(before["balanced"])
    result={"status":solved["status"],"design":design,"resources":resources,
            "solver_input":request,"solver":solved,"balance":{"before":before,"after":None},"assignments":[],
            "resource_observations":[],"witness":None,
            "disclaimer":"Synthetic inert planning only; no execution, timestamps, schedules, measurements or treatment outcomes. Global generated design balance is not resource-specific balance.",
            "pins":{"design_commit":"cfc86a21f2824396a9b8233ec9dee98e12e8b182","design_sha256":DESIGN_SHA,
                    "solver_commit":"0991abdd1fabf9e1dc30a2c2fa94e4be2df40e52","solver_sha256":SOLVER_SHA}}
    if solved["status"]=="infeasible":
        w=solved["witness"];rr=w["rows"];cc=w["neighbor_columns"]
        neighbors=sorted({j for i in rr for j,v in enumerate(costs[i]) if v is not None})
        require(neighbors==cc and len(rr)>sum(capacities[j] for j in cc) and w["deficiency"]==len(rr)-sum(capacities[j] for j in cc))
        result["witness"]={"block_ids":[blocks[i]["block_id"] for i in rr],"resource_ids":[resources[j]["id"] for j in cc],
                           "neighbor_capacity":w["neighbor_capacity"],"deficiency":w["deficiency"]}
        return result
    cols=solved["columns"];require(len(cols)==len(blocks))
    out=[{**b,"resource_id":resources[j]["id"],"cost":costs[i][j]} for i,(b,j) in enumerate(zip(blocks,cols))]
    require(all(r["cost"] is not None for r in out) and sum(r["cost"] for r in out)==solved["cost"])
    used=collections.Counter(cols);require(all(used[j]<=capacities[j] for j in range(len(resources))))
    after=measure(out,names,p);require(before==after)
    result["assignments"]=out;result["balance"]["after"]=after
    for j,r in enumerate(resources):
        assigned=[b for b in out if b["resource_id"]==r["id"]]
        result["resource_observations"].append({"resource_id":r["id"],"used_blocks":len(assigned),"remaining_quota":capacities[j]-len(assigned),
            "observed_treatment_counts":dict(sorted(collections.Counter(t for b in assigned for t in b["treatments"]).items())),
            "observed_parallel_class_counts":dict(sorted(collections.Counter(b["parallel_class_id"] for b in assigned).items()))})
    return result
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1);require(len(raw)<=MAX_BYTES)
        result=build(json.loads(raw.decode(),object_pairs_hook=unique,parse_constant=bad))
        print(json.dumps(result,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False));return 0
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError,KeyError):
        print('{"error":"invalid_request"}');return 2
if __name__=="__main__":sys.exit(main())
