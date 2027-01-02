# Import + function-registry inspect ONLY. No network fetch of any kind.
import importlib.metadata as md
import akshare as ak
names = [n for n in dir(ak) if not n.startswith("_")]
funcs = [n for n in names if callable(getattr(ak, n, None))]
assert len(funcs) > 500, len(funcs)
sample = [n for n in ("stock_zh_a_hist", "index_zh_a_hist", "stock_us_hist") if n in funcs]
print("PASS akshare", md.version("akshare"), "public_names", len(names),
      "public_callables", len(funcs), "known_present", sample, "import-only no-network")
