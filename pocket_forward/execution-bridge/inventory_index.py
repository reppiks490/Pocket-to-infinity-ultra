"""Private local index of the user's original packaged historical inventory.
Search all 44 tables without sending contents externally or enabling provider execution.
Results return stable table/row references and hashes; no raw private rows/paths by default.
"""
import gzip,json,argparse
from pathlib import Path
from pocket_executor import digest, Refused
def index_registry(path,query="",table=None,offset=0,limit=50):
    if not isinstance(query,str) or len(query)>512 or type(offset)is not int or offset<0 or type(limit)is not int or not 1<=limit<=100:raise Refused("invalid query or page")
    p=Path(path)
    if not p.is_file() or p.stat().st_size>32_000_000:raise Refused("registry missing or exceeds compressed bound")
    with gzip.open(p,"rb") as f:raw=f.read(64_000_001)
    if len(raw)>64_000_000:raise Refused("expanded registry exceeds bound")
    data=json.loads(raw);tables=data.get("inventory",{}).get("tables",{})
    if not isinstance(tables,dict):raise Refused("no historical inventory")
    if table is not None and table not in tables:raise Refused("unknown exact table")
    q=query.casefold();counts={};found=[];matched=0
    for name,t in sorted(tables.items()):
        rows=t.get("rows",[])
        if not isinstance(rows,list):raise Refused("invalid inventory table")
        counts[name]=len(rows)
        if table is not None and name!=table:continue
        for i,row in enumerate(rows):
            if q and q not in json.dumps(row,ensure_ascii=False).casefold():continue
            # Only compute the hashes of rows actually retained on this page.
            # Count all matches to preserve exact totals and next_offset.
            if offset<=matched<offset+limit:
                found.append({"table":name,"row":i+1,"row_sha256":digest(row)})
            matched+=1
    return {"tables":len(counts),"total_historical_rows":sum(counts.values()),"matched":matched,"offset":offset,"next_offset":offset+limit if offset+limit<matched else None,"results":found,"raw_rows_exposed":False,"warning":"Historical rows may overlap; not executable tool count."}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("registry");p.add_argument("--query",default="");p.add_argument("--table");p.add_argument("--offset",type=int,default=0);p.add_argument("--limit",type=int,default=50)
    a=p.parse_args();print(json.dumps(index_registry(a.registry,a.query,a.table,a.offset,a.limit),indent=2))
