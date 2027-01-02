import importlib.metadata as md, inspect
import causalpy as cp
exports=[n for n in dir(cp) if not n.startswith("_")]
print("PASS causalpy", md.version("causalpy"), "exports", exports[:40])
print("QUALIFICATION: import/export-inspect only; experiment fit needs PyMC sampling, not run in smoke")
