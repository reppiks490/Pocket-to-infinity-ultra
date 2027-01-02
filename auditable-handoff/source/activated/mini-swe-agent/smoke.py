import importlib.metadata as md, pkgutil
import minisweagent
mods = [m.name for m in pkgutil.iter_modules(minisweagent.__path__)]
assert mods
print("PASS mini-swe-agent", md.version("mini-swe-agent"), "submodules", mods[:25])
print("QUALIFICATION: import/submodule-inspect only; agent run needs LLM keys and executes shell commands, not run")
