# Import-only qualification: NO Sandbox.create (needs key+network).
import inspect, importlib.metadata as md
import e2b
from e2b import Sandbox
assert inspect.isclass(Sandbox)
sig = str(inspect.signature(Sandbox.__init__))
methods = [m for m in ("create", "connect", "kill") if hasattr(Sandbox, m)]
assert methods, dir(Sandbox)
exports = [n for n in dir(e2b) if not n.startswith("_")]
print("PASS e2b", md.version("e2b"), "Sandbox methods", methods, "init", sig[:200])
print("exports", exports[:30])
print("QUALIFICATION: import-only; Sandbox class/config inspected, no sandbox created (needs API key + network)")
