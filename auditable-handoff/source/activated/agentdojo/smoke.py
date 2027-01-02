import importlib.metadata as md, pkgutil, agentdojo
mods=[m.name for m in pkgutil.iter_modules(agentdojo.__path__)]
assert mods, "no submodules"
print("PASS agentdojo", md.version("agentdojo"), "submodules", mods[:20])
print("QUALIFICATION: import/submodule-inspect only; no agent pipeline run (needs LLM keys), no attack tasks executed")
