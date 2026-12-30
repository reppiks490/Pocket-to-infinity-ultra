"""One plan/review MCP interface for local Python, reviewed Node and pinned portable calls."""
import offline_cli as core
from .runtime import Runtime
from .common import Refusal, digest, require


class Combined(Runtime):
    def __init__(self, portable=None):
        super().__init__(portable)
        self.bundles = {}
        # The research core remains usable when Node is absent.
        if core.node_runtime():
            manifest = core.manifest()
            for tool in manifest["tools"]:
                name = tool["id"]
                require(name not in self.catalog, "duplicate operation")
                pin = digest(dict(digest=manifest["digest"], pack=tool["pack"]))
                self.bundles[name] = pin
                self.catalog[name] = dict(route=name,description=tool["title"],kind="local_compute",
                                          permission="local_compute",bundle_sha256=pin)

    @staticmethod
    def _request(name, args):
        try:
            result, code = core.request_local(name,args)
        except core.Refusal:
            raise Refusal("offline runtime unavailable") from None
        require(code==0 and result.get("permission")=="local_compute", "offline request refused")
        return result

    def discover(self, query=None, route=None, limit=10):
        result = super().discover(query,route,limit)
        if route in self.bundles:
            d = self._request("offline.describe",{"id":route})
            require(d["id"]==route, "wrong contract")
            result.update(input_schema=d["input"],output_schema=d["output"],example_arguments=d["example"])
        return result

    def call(self, route, arguments, mode):
        require(type(route) is str and type(arguments) is dict and mode in ("plan","execute"))
        if route not in self.bundles:
            return super().call(route,arguments,mode)
        r = self._request("offline.call",dict(id=route,args=arguments,mode=mode))
        require(r.get("route")==route and r.get("mode")==mode and r.get("offline") is True and
                r.get("bundle_sha256")==self.bundles[route], "unverified offline component")
        result = dict(route=route, mode=mode, attempted=mode=="execute", route_kind="local_compute",
                      trading_authorized=False, production_write_authorized=False, paid_call_authorized=False,
                      input_sha256=digest(arguments), bundle_sha256=self.bundles[route],
                      plan_sha256=digest([self.catalog[route],arguments,r["input_sha256"]]))
        if mode=="plan":
            require(r.get("status")=="SHAPE_CHECKED" and r.get("attempt_count")==0, "invalid plan")
            return dict(result,status="READY_TO_TEST")
        # The worker checks its own JS-canonical digest. Rehash the parsed value under
        # the Python transport convention rather than assuming identical float spelling.
        require(r.get("status")=="EXECUTED" and r.get("validated_output") is True and
                "result" in r and "result_sha256" in r, "unchecked calculation")
        return dict(result,status="EXECUTED",result=r["result"],result_sha256=digest(r["result"]),
                    worker_result_sha256=r["result_sha256"],validated_output=True)
