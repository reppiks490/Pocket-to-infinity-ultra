"""AQ05 V3-B fixed BIBD missing-block contingency and exact bounded alternatives."""
import collections,hashlib,itertools,json,re,sys
DESIGN_SOURCE="# AQ05 V2 resolvable incomplete block design\n\"\"\"Ordinary synthetic materials/classroom design via prime-order affine planes.\"\"\"\nimport argparse\nimport collections\nimport csv\nimport hashlib\nimport itertools\nimport json\nimport re\nimport sys\nPRIMES={2,3,5,7,11,13}\nLABEL=re.compile(r'[A-Za-z0-9][A-Za-z0-9_. -]{0,47}\\Z')\ndef require(ok,code):\n    if not ok:raise ValueError(code)\ndef unique(pairs):\n    d={}\n    for k,v in pairs:\n        require(k not in d,'duplicate_json_key')\n        d[k]=v\n    return d\ndef bad(_):raise ValueError('nonfinite_json')\ndef generate(req):\n    require(isinstance(req,dict) and set(req) <= {'order','treatments','seed'},'unknown_keys')\n    p=req.get('order'); require(type(p) is int and p in PRIMES,'unsupported_prime_order')\n    names=req.get('treatments')\n    require(isinstance(names,list) and len(names)==p*p,'requires_order_squared_treatments')\n    require(all(isinstance(v,str) and LABEL.fullmatch(v) and v==v.strip() for v in names),'invalid_label')\n    require(len(set(names))==len(names),'duplicate_labels')\n    seed=req.get('seed','')\n    require(isinstance(seed,str) and len(seed)<=128 and seed.isascii(),'invalid_seed')\n    def order(items,domain):\n        if not seed:return list(items)\n        return sorted(items,key=lambda i:(hashlib.sha256(seed.encode()+b'\\0'+domain.encode()+b'\\0'+str(i).encode()).digest(),i))\n    # Points (x,y) over Z/pZ: a finite affine plane since p is prime.\n    # Vertical lines x=b and all slope/intercept lines y=m*x+b.\n    # Each direction is a parallel class partitioning all p^2 points.\n    point_order=order(range(p*p),'labels')\n    label=lambda x,y:names[point_order[x*p+y]]\n    blocks=[]\n    for direction in order(range(p+1),'directions'):\n        cid=f'C{direction+1:02d}'\n        for intercept in order(range(p),f'blocks-{direction}'):\n            members=([label(intercept,y) for y in range(p)] if direction==p else\n                     [label(x,(direction*x+intercept)%p) for x in range(p)])\n            blocks.append({'parallel_class_id':cid,'block_id':f'{cid}-B{intercept+1:02d}','treatments':members})\n    # Count generated membership, not merely the theoretical parameters.\n    reps=collections.Counter()\n    pairs=collections.Counter()\n    byclass=collections.defaultdict(list)\n    for b in blocks:\n        row=b['treatments']\n        require(len(row)==p and len(set(row))==p,'internal_block_invariant')\n        reps.update(row)\n        pairs.update(frozenset(pair) for pair in itertools.combinations(row,2))\n        byclass[b['parallel_class_id']].append(row)\n    classes=[]\n    for cid,rows in sorted(byclass.items()):\n        partition=(len(rows)==p and collections.Counter(itertools.chain.from_iterable(rows))=={t:1 for t in names})\n        classes.append({'parallel_class_id':cid,'block_count':len(rows),'partition':partition})\n    total_pairs=p*p*(p*p-1)//2\n    missing=total_pairs-len(pairs)\n    repeated=sum(n-1 for n in pairs.values())\n    allclasses=len(classes)==p+1 and all(x['partition'] for x in classes)\n    balanced=(missing==0 and repeated==0 and allclasses and len(blocks)==p*(p+1) and reps=={t:p+1 for t in names})\n    require(balanced,'internal_balance_invariant')\n    return {'schema':'aq05.affine-bibd.v1','order':p,'seed':seed,'treatments':names,\n            'parameters':{'v':p*p,'b':p*(p+1),'r':p+1,'k':p,'lambda':1},\n            'blocks':blocks,'diagnostics':{'balanced':balanced,'all_parallel_classes_partition':allclasses,\n              'distinct_pairs':len(pairs),'missing_pairs':missing,'repeated_pairs':repeated,\n              'treatment_replications':dict(reps),'parallel_classes':classes}}\ndef main():\n    parser=argparse.ArgumentParser(description=__doc__)\n    parser.add_argument('--csv',action='store_true')\n    args=parser.parse_args()\n    try:\n        raw=sys.stdin.buffer.read(65537)\n        require(len(raw)<=65536,'input_limit')\n        result=generate(json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=bad))\n    except (ValueError,UnicodeError,RecursionError) as exc:\n        print('refused: '+str(exc),file=sys.stderr);return 2\n    if args.csv:\n        w=csv.writer(sys.stdout,lineterminator='\\n')\n        w.writerow(['parallel_class_id','block_id']+[f'member_{i+1}' for i in range(result['order'])])\n        w.writerows([b['parallel_class_id'],b['block_id'],*b['treatments']] for b in result['blocks'])\n    else:\n        print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))\n    return 0\nif __name__=='__main__':sys.exit(main())\n"
DESIGN_SHA="41bd285fff9c8a50e9b8b77d8aa861eca7ee6e783eefbc39a047541a3c21cd42"
MAX_BYTES=262144
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,47}")
SCORE_FIELDS=["missing_pairs","repeated_pair_occurrences","replication_deficit","replication_excess","parallel_class_missing_treatments","parallel_class_excess_occurrences","replacement_count"]
def require(ok):
    if not ok:raise ValueError("invalid_request")
def fail(_=None):raise ValueError("invalid_request")
def unique(pairs):
    d={}
    for k,v in pairs:
        require(k not in d);d[k]=v
    return d
def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
require(hashlib.sha256(DESIGN_SOURCE.encode()).hexdigest()==DESIGN_SHA)
_design={"__name__":"aq05_bibd_pinned"}
exec(compile(DESIGN_SOURCE,"aq05_bibd_pinned.py","exec"),_design)
def metrics(rows,labels,p,details=False):
    names=sorted(labels);reps=collections.Counter();pairs=collections.Counter();classes=collections.Counter()
    for r in rows:
        members=r["treatments"];cid=r["parallel_class_id"]
        reps.update(members);pairs.update(itertools.combinations(sorted(members),2));classes.update((cid,t) for t in members)
    allpairs=list(itertools.combinations(names,2));missing=[list(x) for x in allpairs if not pairs[x]]
    repeated=[{"pair":list(x),"occurrences":pairs[x],"excess":pairs[x]-1} for x in allpairs if pairs[x]>1]
    rep_rows=[{"treatment":t,"observed":reps[t],"expected":p+1,"deficit":max(0,p+1-reps[t]),"excess":max(0,reps[t]-p-1)} for t in names]
    class_rows=[{"parallel_class_id":f"C{i:02d}","missing_treatments":[t for t in names if not classes[(f"C{i:02d}",t)]],
                 "repeated_treatments":[{"treatment":t,"occurrences":classes[(f"C{i:02d}",t)],"excess":classes[(f"C{i:02d}",t)]-1} for t in names if classes[(f"C{i:02d}",t)]>1]} for i in range(1,p+2)]
    score=[len(missing),sum(x["excess"] for x in repeated),sum(x["deficit"] for x in rep_rows),sum(x["excess"] for x in rep_rows),
           sum(len(x["missing_treatments"]) for x in class_rows),sum(y["excess"] for x in class_rows for y in x["repeated_treatments"])]
    return {"score":score,"block_count":len(rows),"missing_pairs":missing,"repeated_pairs":repeated,"treatment_replications":rep_rows,"class_deficits":class_rows} if details else score
def build(q):
    require(type(q) is dict and set(q)=={"design","dropped_block_ids","candidates","max_replacements"})
    require(type(q["design"]) is dict and type(q["design"].get("order")) is int and q["design"]["order"] in (2,3,5))
    design=_design["generate"](q["design"]);p=design["order"];labels=design["treatments"];byid={b["block_id"]:b for b in design["blocks"]}
    drop=q["dropped_block_ids"];require(type(drop) is list and all(type(v) is str and v in byid for v in drop) and len(set(drop))==len(drop))
    dropped=set(drop);retained=[b for b in design["blocks"] if b["block_id"] not in dropped]
    candidates=q["candidates"];cap=q["max_replacements"];require(type(candidates) is list and len(candidates)<=12 and type(cap) is int and 0<=cap<=min(12,len(drop)))
    seen=set();clean=[]
    for c in candidates:
        require(type(c) is dict and set(c)=={"id","target_block_id","treatments"})
        cid=c["id"];target=c["target_block_id"];members=c["treatments"]
        require(type(cid) is str and ID.fullmatch(cid) and cid not in seen);seen.add(cid)
        require(type(target) is str and target in dropped)
        require(type(members) is list and len(members)==p and all(type(t) is str and t in labels for t in members) and len(set(members))==p)
        clean.append({"id":cid,"target_block_id":target,"treatments":members})
    clean.sort(key=lambda c:c["id"])
    baseline=metrics(retained,labels,p,True)
    def projection(chosen):
        return retained+[{"block_id":c["target_block_id"],"parallel_class_id":byid[c["target_block_id"]]["parallel_class_id"],"treatments":c["treatments"],"candidate_id":c["id"]} for c in chosen]
    plans=[]
    for mask in range(1<<len(clean)):
        chosen=[c for i,c in enumerate(clean) if mask&(1<<i)]
        if len(chosen)>cap or len(set(c["target_block_id"] for c in chosen))!=len(chosen):continue
        val=metrics(projection(chosen),labels,p)+[len(chosen)]
        plans.append((tuple(val),tuple(c["id"] for c in chosen),chosen))
    plans.sort(key=lambda x:(x[0],x[1]));best=plans[0]
    return {"schema":"aq05.bibd-contingency.v1","design":design,"design_sha256":digest(design),
            "explicit_dropped_block_ids":sorted(drop),"retained_block_ids":[r["block_id"] for r in retained],"retained":baseline,
            "candidates":clean,"max_replacements":cap,"objective_fields":SCORE_FIELDS,"objective_policy":"lexicographic minimize listed deficits, then replacement count; canonical candidate IDs break exact objective ties",
            "single_candidate_projections":[{"candidate_id":c["id"],"admissible":cap>=1,"objective":metrics(projection([c]),labels,p)+[1]} for c in clean],
            "enumerated_subsets":1<<len(clean),"admissible_plans":len(plans),"optimal_objective_ties":sum(v[0]==best[0] for v in plans),
            "top_plans":[{"candidate_ids":list(v[1]),"objective":list(v[0])} for v in plans[:5]],
            "best":{"candidate_ids":list(best[1]),"objective":list(best[0]),"metrics":metrics(projection(best[2]),labels,p,True),
                    "hypothetical_replacements":[{"target_block_id":c["target_block_id"],"candidate_id":c["id"],"treatments":c["treatments"]} for c in best[2]]},
            "applied":False,"disclaimer":"Synthetic planned incidence only; retained and hypothetical candidate membership is not measured outcomes or actual replacement. Original design unchanged. No candidate generated or scheduled. Optimal only among explicit bounded candidate subsets under listed lexicographic objective.",
            "pin":{"commit":"b88e6ffad77ca272f42896fa804b7b545419e747","incomplete_block_sha256":DESIGN_SHA}}
def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1);require(len(raw)<=MAX_BYTES)
        q=json.loads(raw.decode(),object_pairs_hook=unique,parse_constant=fail)
        print(canonical(build(q)));return 0
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError,KeyError):
        print('{"error":"invalid_request"}');return 2
if __name__=="__main__":sys.exit(main())
