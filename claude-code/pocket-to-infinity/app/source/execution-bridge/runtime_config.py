"""Operator-owned manifest loader for existing authorized MCP services.
A model cannot create grants or supply commands/endpoints through MCP.
The default is discovery only; review explicit exact tool/schema before enabling.
"""
import json,re,threading
from pathlib import Path
from pocket_executor import Executor,Refused,ProviderError,digest
from mcp_http import MCPClient,HTTPTransport
from mcp_stdio_client import StdioTransport
from mcp_dispatch import ApprovedMCPAdapter,Grant
class Runtime:
    def __init__(self,config,allow_local_exec=False,transport_factory=None):
        if not isinstance(config,dict) or set(config)-{"providers","allow_partial_providers"} or "providers" not in config or not isinstance(config["providers"],list):raise Refused("invalid local provider configuration")
        if len(config["providers"])>128:raise Refused("provider count exceeds reviewed deployment bound")
        if type(config.get("allow_partial_providers",False)) is not bool:raise Refused("invalid partial-provider flag")
        self.provider_status={};self.config=config;self.allow_local_exec=allow_local_exec;self.transport_factory=transport_factory
        self.clients={};self.transports=[];self.proposals=[];bindings={}
        self._transport_ids={};self.cleanup_pending=[];self.closed=False;self._close_lock=threading.RLock()
        try:
            for p in config["providers"]:
                if not isinstance(p,dict) or set(p)-{"id","transport","endpoint","argv","cwd","grants"}:raise Refused("unknown config field")
                ident=p.get("id")
                if not isinstance(ident,str) or not re.fullmatch(r"[a-z][a-z0-9_-]{1,39}",ident) or ident in self.provider_status:raise Refused("invalid or duplicate provider identity")
                typ=p.get("transport")
                if typ not in ("https","stdio"):raise Refused("unsupported provider transport")
                if typ=="stdio" and not allow_local_exec:raise Refused("local provider starts require explicit operator flag")
                try:
                    t=transport_factory(p) if transport_factory else (HTTPTransport(p["endpoint"]) if typ=="https" else StdioTransport(p["argv"],p["cwd"]))
                except (ProviderError,OSError):
                    # In partial mode a provider may be unavailable before returning
                    # a transport (e.g. an OS process-start failure). No transport or
                    # grant exists yet; do not abort healthy providers or retry.
                    # Refused, malformed config, and authorization violations still
                    # propagate fail-closed; factory owns any pre-return resources.
                    if not config.get("allow_partial_providers",False):raise
                    self.provider_status[ident]="UNAVAILABLE"
                    continue
                if id(t) in self._transport_ids:raise Refused("transport instance reused across providers")
                self._transport_ids[id(t)]=ident;self.transports.append(t);c=MCPClient(t)
                try:
                    c.initialize();live=c.list_tools()
                except (ProviderError,OSError):
                    if not config.get("allow_partial_providers",False):raise
                    # The transport may also fail with an OS error after construction
                    # (during initialization or tool discovery). Treat it as unavailable,
                    # never as a permission success; no retry or grant is created.
                    # Preserve healthy providers even if disposal of the failed one is
                    # uncertain. The failed transport never receives bindings.
                    disposed=self._try_close(t)
                    self.provider_status[ident]="UNAVAILABLE" if disposed else "UNAVAILABLE_CLEANUP_PENDING"
                    continue
                # Discovery alone is not successful admission. Keep new proposals
                # provisional until the reviewed binding discovery also completes.
                names=set();proposals=[]
                for x in live:
                    if not isinstance(x,dict) or not isinstance(x.get("name"),str) or not isinstance(x.get("inputSchema"),dict) or x["name"] in names:raise Refused("invalid/duplicate upstream schema")
                    names.add(x["name"])
                    proposals.append({"provider":ident,"tool_name":x["name"],"route":ident+".t_"+digest(x["name"])[:20],"schema_sha256":digest(x["inputSchema"]),"state":"NEEDS_OWNER_REVIEW","free_read_only_verified":False})
                grants=[]
                for g in p.get("grants",[]):
                    if not isinstance(g,dict) or set(g)!={"route","tool_name","schema_sha256","free_read_only_verified"} or g["free_read_only_verified"] is not True:raise Refused("unreviewed grant")
                    grants.append(Grant(g["route"],ident,g["tool_name"],g["schema_sha256"],True))
                if len(grants)>10000:raise Refused("too many grants")
                if grants:
                    a=ApprovedMCPAdapter(ident,c.list_tools,c.call_tool)
                    try:approved=a.bind(grants)
                    except (ProviderError,OSError):
                        if not config.get("allow_partial_providers",False):raise
                        # A temporary failure during exact binding discovery is
                        # still provider unavailability. No partial grant or retry.
                        c.version=None;c.session=None
                        disposed=self._try_close(t)
                        self.provider_status[ident]="UNAVAILABLE" if disposed else "UNAVAILABLE_CLEANUP_PENDING"
                        continue
                    for key,route in approved.items():
                        if key in bindings:raise Refused("route collision across providers")
                        bindings[key]=route
                        if len(bindings)>50000:raise Refused("total grants exceed reviewed deployment bound")
                self.clients[ident]=c;self.proposals.extend(proposals)
                self.provider_status[ident]="BOUND" if grants else "DISCOVERED"
            self.executor=Executor(approved_bindings=bindings)
        except BaseException as primary:
            # This object will not be returned. Try every transport, then one bounded
            # retry of only the failures. Keep the primary error and redact cleanup details.
            for _ in range(2):
                try:self.close()
                except ProviderError:continue
                else:break
            if self.cleanup_pending:
                note="Provider cleanup pending: "+", ".join(self.cleanup_pending)
                if hasattr(primary,"add_note"):primary.add_note(note)
            raise
    def _try_close(self,t):
        ident=self._transport_ids[id(t)]
        try:
            close=getattr(t,"close",None)
            if callable(close):close()
        except Exception:
            if ident not in self.cleanup_pending:self.cleanup_pending.append(ident)
            return False
        self.transports=[other for other in self.transports if other is not t]
        self._transport_ids.pop(id(t),None)
        if ident in self.cleanup_pending:self.cleanup_pending.remove(ident)
        return True
    def close(self):
        with self._close_lock:
            self.closed=True
            # Invalidate all negotiated sessions before teardown so retained Executor
            # route closures cannot call a transport after close, even if disposal fails.
            for c in self.clients.values():c.version=None;c.session=None
            for t in reversed(self.transports[:]):
                ident=self._transport_ids[id(t)]
                disposed=self._try_close(t)
                self.provider_status[ident]="CLOSED" if disposed else "CLEANUP_PENDING"
            if self.cleanup_pending:raise ProviderError("provider cleanup pending: "+", ".join(self.cleanup_pending))
    @classmethod
    def from_file(cls,path,allow_local_exec=False):
        f=Path(path)
        if f.stat().st_size>16_000_000:raise Refused("config too large")
        return cls(json.loads(f.read_text()),allow_local_exec=allow_local_exec)

def main():
    import argparse
    a=argparse.ArgumentParser()
    a.add_argument("config")
    a.add_argument("--allow-local-exec",action="store_true")
    a.add_argument("--route")
    a.add_argument("--args",default="{}")
    a.add_argument("--execute",action="store_true")
    n=a.parse_args()
    runtime=Runtime.from_file(n.config,n.allow_local_exec)
    try:
        if n.route:out=runtime.executor.run(n.route,json.loads(n.args),"execute" if n.execute else "plan")
        else:out={"discovered":runtime.proposals,"bound_routes":runtime.executor.list(),"provider_status":runtime.provider_status}
        print(json.dumps(out,indent=2))
    finally:runtime.close()
if __name__=="__main__":main()
