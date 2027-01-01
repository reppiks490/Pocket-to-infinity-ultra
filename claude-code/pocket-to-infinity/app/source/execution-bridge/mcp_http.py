"""Optional operator-configured Streamable HTTP adapter, MCP 2025-11-25.
Use the user's existing authorized connection. Does not obtain or bypass credentials.
No endpoints, auth headers or tool grants are accepted from agent tool arguments.
"""
from __future__ import annotations
import json,ipaddress,socket,uuid,threading
from urllib.parse import urlsplit
from urllib.request import build_opener, Request
from urllib.error import HTTPError,URLError
from pocket_executor import NoRedirect,Refused,ProviderError,MAX_RESPONSE,canonical
class HTTPTransport:
    def __init__(self,endpoint,auth_headers=None):
        p=urlsplit(endpoint)
        if p.scheme!="https" or not p.hostname or p.username or p.password or p.fragment or p.query or (p.port not in (None,443)):
            raise Refused("operator must configure a fixed HTTPS endpoint")
        # This class is local/operator-only. Do not expose endpoint configuration on a public service.
        try: ips={x[4][0] for x in socket.getaddrinfo(p.hostname,443,type=socket.SOCK_STREAM)}
        except OSError:raise Refused("endpoint DNS unavailable") from None
        if not ips or any(not ipaddress.ip_address(ip).is_global for ip in ips):raise Refused("private or non-global endpoint refused")
        self.endpoint=endpoint;self.auth_headers=auth_headers or (lambda:{})
    def post(self,message,headers):
        auth=self.auth_headers() # supplied by an existing authorized host session; no credential acquisition
        if not isinstance(auth,dict) or set(auth)-{"Authorization"}:raise Refused("unsupported auth header")
        h={"Accept":"application/json, text/event-stream","Content-Type":"application/json","User-Agent":"Pocket-Execution-Proof/0.1",**headers,**auth}
        try:
            with build_opener(NoRedirect()).open(Request(self.endpoint,data=canonical(message),headers=h,method="POST"),timeout=12) as response:
                data=response.read(MAX_RESPONSE+1)
                if len(data)>MAX_RESPONSE:raise ProviderError("MCP response too large")
                return response.status,dict(response.headers.items()),data.decode("utf-8")
        except HTTPError as e:raise ProviderError(f"MCP HTTP {e.code}; connect through supported authorization, no retry") from None
        except (URLError,TimeoutError,UnicodeError) as e:raise ProviderError(type(e).__name__) from None

class MCPClient:
    def __init__(self,transport):
        self.transport=transport;self.version=None;self.session=None;self._flight=threading.Lock()
    def _invalidate(self):
        # A broken/ambiguous exchange cannot be resumed with a stale negotiated session.
        self.version=None;self.session=None
        close=getattr(self.transport,"close",None)
        if callable(close):
            try:close()
            except Exception:pass  # preserve the original protocol/transport error
    def _fail(self,message):
        self._invalidate();raise ProviderError(message)
    def _send(self,method,params=None,notification=False):
        req={"jsonrpc":"2.0","method":method}
        if params is not None:req["params"]=params
        rid=None if notification else str(uuid.uuid4())
        if rid is not None:req["id"]=rid
        headers={"Mcp-Method":method}
        if method=="tools/call":headers["Mcp-Name"]=params["name"]
        if self.version:headers["MCP-Protocol-Version"]=self.version
        if self.session:headers["Mcp-Session-Id"]=self.session
        try:response=self.transport.post(req,headers)
        except (ProviderError,OSError):
            self._invalidate();raise
        # A malformed transport return is an ambiguous exchange, not a safe
        # parser retry. Validate before unpacking so no stale session survives
        # a missing or malformed response tuple.
        if not isinstance(response,(tuple,list)) or len(response)!=3:self._fail("invalid MCP transport response; connection invalidated")
        status,raw_headers,body=response
        if type(status) is not int or not 100<=status<=599:self._fail("invalid MCP transport status; connection invalidated")
        if not isinstance(raw_headers,dict) or any(not isinstance(k,str) or not isinstance(v,str) for k,v in raw_headers.items()):self._fail("invalid MCP headers")
        h={k.lower():v for k,v in raw_headers.items()}
        session_headers=[v for k,v in raw_headers.items() if k.lower()=="mcp-session-id"]
        if len(session_headers)>1:self._fail("ambiguous MCP session header")
        if session_headers:
            offered=session_headers[0]
            if not 1<=len(offered)<=1024 or any(not 33<=ord(c)<=126 for c in offered):self._fail("invalid MCP session identity")
            if method!="initialize" and offered!=self.session:self._fail("MCP session identity changed; connection invalidated")
        if notification:
            if status not in (200,202,204):self._fail("notification refused")
            return None
        if status!=200:self._fail(f"unexpected MCP HTTP {status}")
        content=h.get("content-type","").split(";",1)[0].strip().lower()
        try:
            from security_boundary import parse_provider_json
            if not isinstance(body,str) or len(body.encode("utf-8",errors="strict"))>MAX_RESPONSE:
                raise ValueError("MCP response exceeds bound")
            def parse(text):return parse_provider_json(text.encode("utf-8",errors="strict"))
            if content=="application/json":messages=[parse(body)]
            elif content=="text/event-stream":
                messages=[]
                for block in body.replace("\r\n","\n").replace("\r","\n").split("\n\n"):
                    lines=[line[6:] if line[5:6]==" " else line[5:] for line in block.split("\n") if line.startswith("data:")]
                    if lines:
                        if len(messages)>=1024:raise ValueError("Too many MCP events")
                        messages.append(parse("\n".join(lines)))
            else:self._fail("unsupported MCP content type")
        except (ValueError,TypeError,AttributeError,UnicodeError,RecursionError):self._fail("invalid or excessive MCP JSON/SSE response")
        if any(isinstance(x,dict) and "method" in x and "id" in x for x in messages):self._fail("server request unsupported; fail closed")
        result=[x for x in messages if isinstance(x,dict) and x.get("id")==rid and x.get("jsonrpc")=="2.0"]
        if len(result)!=1:self._fail("MCP response identity mismatch; connection invalidated")
        envelope=result[0]
        if "error" in envelope:
            if "result" in envelope or not isinstance(envelope["error"],dict):self._fail("invalid MCP error envelope")
            # A valid provider-declared RPC error is not a transport interruption.
            raise ProviderError("MCP returned error or missing result")
        if not isinstance(envelope.get("result"),dict):self._fail("invalid MCP result object")
        if method=="initialize":self.session=h.get("mcp-session-id")
        return envelope["result"]
    def initialize(self):
        if not self._flight.acquire(blocking=False):raise Refused("MCP client single-flight; concurrent request refused")
        try:return self._initialize()
        finally:self._flight.release()
    def _initialize(self):
        self.version=None;self.session=None
        try:
            r=self._send("initialize",{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"pocket-execution-bridge","version":"0.1.0"}})
            self.version=r.get("protocolVersion")
            caps=r.get("capabilities")
            if self.version not in ("2025-03-26","2025-06-18","2025-11-25") or not isinstance(caps,dict) or not isinstance(caps.get("tools"),dict):raise ProviderError("unsupported protocol or missing tools")
            self._send("notifications/initialized",notification=True)
            return r
        except ProviderError:
            self._invalidate();raise
    def list_tools(self):
        if not self._flight.acquire(blocking=False):raise Refused("MCP client single-flight; concurrent request refused")
        try:return self._list_tools()
        finally:self._flight.release()
    def _list_tools(self):
        if not self.version:raise Refused("initialize first")
        results=[];cursor=None;seen=set()
        for _ in range(100):
            r=self._send("tools/list",{"cursor":cursor} if cursor else {})
            if not isinstance(r.get("tools"),list):self._fail("invalid tool list")
            results.extend(r["tools"])
            if len(results)>10000:self._fail("tool count exceeds configured limit")
            cursor=r.get("nextCursor")
            if cursor is None or cursor=="":return results
            if not isinstance(cursor,str):self._fail("invalid MCP pagination cursor")
            try:valid=len(cursor.encode("utf-8"))<=4096
            except UnicodeError:valid=False
            if not valid:self._fail("invalid MCP pagination cursor")
            if cursor in seen:self._fail("cursor loop")
            seen.add(cursor)
        self._fail("pagination limit")
    def call_tool(self,name,arguments):
        if not self._flight.acquire(blocking=False):raise Refused("MCP client single-flight; concurrent request refused")
        try:return self._call_tool(name,arguments)
        finally:self._flight.release()
    def _call_tool(self,name,arguments):
        if not self.version:raise Refused("initialize first")
        r=self._send("tools/call",{"name":name,"arguments":arguments})
        if r.get("isError") or r.get("resultType")=="input_required":raise ProviderError("MCP tool failed or needs operator input")
        return r
