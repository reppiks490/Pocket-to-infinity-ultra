"""Local lookup of the complete bundled user-owned registry, no network."""
import gzip,json,heapq,sys
from pathlib import Path
from pocket_executor import Route,Refused,noargs,search_args,get_args,digest
class Catalog:
    def __init__(self,path):
        p=Path(path)
        if not p.is_file() or p.stat().st_size>8_000_000:raise Refused("invalid bundled registry archive")
        with gzip.open(p,"rb") as f:raw=f.read(32_000_001)
        if len(raw)>32_000_000:raise Refused("registry exceeds bound")
        self.data=json.loads(raw)
        d=self.data
        sk=d.get("skills",{});hf=d.get("public_ecosystem",{}).get("hugging_face",{})
        self.groups={
          "recipe":d.get("recipes",[]),"tool":d.get("actions",[]),"skill":sk.get("current",[])+sk.get("archived",[])+[{**x,"name":x.get("skill") or x.get("name")} for x in sk.get("owned",[])]+sk.get("bundled",[]),
          "repository":d.get("repositories",{}).get("repositories",[]),"plugin":d.get("plugins",{}).get("manifests",[]),"mcp":d.get("mcp_servers",[]),
          "ecosystem":d.get("public_ecosystem",{}).get("github",[]),"model":hf.get("models",[]),"space":hf.get("spaces",[]),"dataset":hf.get("datasets",[]),
          "workflow":d.get("workflows",{}).get("workflows",[]),"adapter":d.get("adapters",{}).get("adapters",[]),"frontier":d.get("frontier_capabilities",{}).get("capabilities",[]),"plugin_lead":d.get("plugin_directory_leads",{}).get("entries",[])
        }
        if d.get("embedded_galaxy_index") is True:
            page=(p.parent.parent/"Pocket-Galaxy.html").read_text(encoding="utf8")
            block=page.split('<script id="snapshot" type="application/json">',1)
            if len(block)!=2:raise Refused("Missing embedded catalog")
            index=json.loads(block[1].split("</script>",1)[0])
            for row in index['rows']:
                if row[0] in self.groups:
                    self.groups[row[0]].append(dict(zip(index['fields'],row)))
            if any(len(v)!=index['counts'][k] for k,v in self.groups.items()):
                raise Refused("Incomplete embedded catalog")
        self.counts={k:len(v) for k,v in self.groups.items()}
        self._search_index=None
        self._search_bytes=0
        self._exact_index=None
    def _indexed_records(self,kind):
        # Immutable packaged source. Build labels once, but normalize full rows
        # only as needed; cap retained strings using Python's actual object size.
        if self._search_index is None:
            self._search_index={}
            for k,records in self.groups.items():
                indexed=[]
                for row in records:
                    if not isinstance(row,dict):continue
                    label=next((row.get(x) for x in ("name","title","id","full_name","repo","repository","repo_id","slug","skill","plugin_id") if isinstance(row.get(x),str)),"")
                    if label:indexed.append([k,label,label.casefold(),row,None])
                self._search_index[k]=indexed
        for k,records in self._search_index.items():
            if kind in ("any",k):yield from records
    def _exact_records(self,kind,q):
        # Immutable rows and folded labels already exist in the bounded
        # search index. Store only references, never query or result text.
        # Disable the extra map for unusually large registries to bound cost.
        if self._exact_index is None:
            if sum(self.counts.values())>12000:
                self._exact_index=False
            else:
                by_label={}
                for entry in self._indexed_records("any"):
                    by_label.setdefault(entry[2],[]).append(entry)
                self._exact_index=by_label
        if self._exact_index is False:
            yield from self._indexed_records(kind)
        else:
            for entry in self._exact_index.get(q,()):
                if kind in ("any",entry[0]):yield entry
    def _normalized(self,entry):
        if entry[4] is not None:return entry[4]
        text=json.dumps(entry[3],ensure_ascii=False).casefold()
        size=sys.getsizeof(text)
        if self._search_bytes+size<=24*1024*1024:
            entry[4]=text
            self._search_bytes+=size
        return text
    def overview(self):return {"name":self.data["name"],"registry_version":self.data["version"],"counts":self.counts,"source":"bundled registry","live_provider_calls":False}
    def search(self,a):
        q=a["query"].casefold();kind=a["kind"];maxn=a.get("limit",1)
        def matches():
            candidates=(self._exact_records(kind,q) if a["operation"]=="get" else self._indexed_records(kind))
            for entry in candidates:
                k,label,fold,row,_=entry
                # Exact get never needed the serialized body. Preserve the
                # previous ranking (score, kind, original label) and stable ties.
                if fold==q:score=0
                elif a["operation"]=="get":continue
                elif q in fold:score=1
                elif q in self._normalized(entry):score=2
                else:continue
                yield (score,k,label,row)
        rows=heapq.nsmallest(1 if a["operation"]=="get" else maxn,matches(),key=lambda x:(x[0],x[1],x[2]))
        def compact(row):
            bound=100000 if a["operation"]=="get" else 1600
            return {k:(v[:bound]+"…" if isinstance(v,str) and len(v)>bound else v) for k,v in row.items()}
        return {"query":a["query"],"count":len(rows),"records":[{"kind":k,"name":label,"record":compact(row)} for _,k,label,row in rows],"source":"bundled registry","live_provider_calls":False}
    def routes(self):
        return {"pocket.overview":Route("Local bundled registry summary","bundled registry","local_compute",lambda a,http:self.overview(),noargs),"pocket.search":Route("Local bundled registry search","bundled registry","local_compute",lambda a,http:self.search(a),search_args),"pocket.get":Route("Local exact bundled registry lookup","bundled registry","local_compute",lambda a,http:self.search(a),get_args)}
