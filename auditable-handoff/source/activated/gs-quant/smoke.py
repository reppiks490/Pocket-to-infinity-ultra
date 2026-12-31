import importlib.metadata as md, pkgutil, gs_quant
mods = [m.name for m in pkgutil.iter_modules(gs_quant.__path__)]
assert mods, "no submodules"
extra = None
try:
    from gs_quant.datetime import date_rule
    extra = "gs_quant.datetime.date_rule import ok"
except Exception as e:
    extra = f"datetime submodule: {type(e).__name__}: {e}"[:200]
print("PASS gs-quant", md.version("gs-quant"), "submodules", mods[:25], extra)
print("QUALIFICATION: import/submodule-inspect only; pricing/session APIs need Goldman Marquee credentials, none used, no network")
