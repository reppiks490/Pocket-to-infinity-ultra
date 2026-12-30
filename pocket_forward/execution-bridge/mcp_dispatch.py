"""Generic MCP client-side adapter registration. Operator supplies an already authenticated,
authorized host transport. No credential injection, URL inputs, raw shell or auto-install.
Discovery is not authorization. One immutable schema pin per approved method.
"""
from dataclasses import dataclass
from typing import Callable
from pocket_executor import Route, Refused, ProviderError, canonical, digest
import re,json

@dataclass(frozen=True)
class Grant:
    route: str
    provider: str
    tool_name: str
    schema_sha256: str
    free_read_only_verified: bool
    # optional stable provider route reference (not credentials)
    output_schema_sha256: str | None = None
    
from schema_extended import validate_json

class ApprovedMCPAdapter:
    """Works with an injected host SDK: list_tools() and call_tool(name, arguments).
    Do not use catalog descriptions as commands or trust tool annotations alone.
    The caller must independently review the real provider's read-only/no-cost behavior.
    """
    def __init__(self,provider:str,list_tools:Callable,call_tool:Callable):
        self.provider=provider;self.list_tools=list_tools;self.call_tool=call_tool
    def bind(self,grants):
        live=self.list_tools()
        if not isinstance(live,list) or any(not isinstance(x,dict) or not isinstance(x.get("name"),str) for x in live):raise Refused("invalid live tools list")
        by={x["name"]:x for x in live}
        if len(by)!=len(live):raise Refused("duplicate live tool identities")
        result={}
        for g in grants:
            if type(g) is not Grant or g.provider!=self.provider or g.free_read_only_verified is not True or not re.fullmatch(r"[a-z][a-z0-9_.-]{2,80}",g.route) or g.route in result:raise Refused("unreviewed or duplicate grant")
            if g.output_schema_sha256 is not None and (not isinstance(g.output_schema_sha256,str) or not re.fullmatch(r"[0-9a-f]{64}",g.output_schema_sha256)):raise Refused("invalid output schema pin")
            t=by.get(g.tool_name)
            if not t or not isinstance(t.get("inputSchema"),dict) or digest(t["inputSchema"])!=g.schema_sha256:raise Refused("missing or changed upstream schema")
            output_pin=None
            if g.output_schema_sha256 is not None:
                if not isinstance(t.get("outputSchema"),dict) or digest(t["outputSchema"])!=g.output_schema_sha256:raise Refused("missing or changed upstream output schema")
                output_pin=canonical(t["outputSchema"])
            # Keep immutable reviewed bytes separate from externally returned descriptor/schema.
            pin=canonical(t["inputSchema"])
            schema=json.loads(pin)
            def validate(a,pinned=pin):
                if not isinstance(a,dict) or len(canonical(a))>32768:raise Refused("argument size/type")
                # Break caller aliases before live discovery or provider callbacks.
                snapshot=json.loads(canonical(a))
                return validate_json(snapshot,json.loads(pinned))
            def execute(a,http,grant=g,pinned=pin,pinned_output=output_pin):
                current=self.list_tools()
                matches=[x for x in current if x.get("name")==grant.tool_name]
                if len(matches)!=1 or digest(matches[0].get("inputSchema"))!=grant.schema_sha256:raise Refused("live schema changed; review required")
                if pinned_output is not None and (not isinstance(matches[0].get("outputSchema"),dict) or digest(matches[0]["outputSchema"])!=grant.output_schema_sha256):raise Refused("live output schema changed; review required")
                snapshot=json.loads(canonical(a))
                validate_json(snapshot,json.loads(pinned))
                value=self.call_tool(grant.tool_name,snapshot)
                if not isinstance(value,dict) or value.get("isError") is True or "error" in value or ("content" not in value and "structuredContent" not in value):raise ProviderError("upstream returned failure or invalid MCP result")
                if pinned_output is not None:
                    if "structuredContent" not in value:raise ProviderError("upstream omitted pinned structured output")
                    try:
                        structured=json.loads(canonical(value["structuredContent"]))
                        validate_json(structured,json.loads(pinned_output))
                    except Exception:raise ProviderError("upstream structured output did not match reviewed schema") from None
                    value={**value,"structuredContent":structured}
                return value
            result[g.route]=Route("Owner-reviewed upstream MCP read: "+g.tool_name,self.provider,"public_read",execute,validate,g.tool_name,schema)
        return result
