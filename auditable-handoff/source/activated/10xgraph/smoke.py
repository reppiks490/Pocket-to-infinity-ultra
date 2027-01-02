import importlib.metadata as md, importlib
dist=md.distribution("10xgraph")
tops=[]
try:
    tl=dist.read_text("top_level.txt")
    if tl: tops=[l.strip() for l in tl.splitlines() if l.strip()]
except Exception: pass
if not tops:
    tops=sorted({str(f).split("/")[0].removesuffix(".py") for f in (dist.files or [])
                 if str(f).endswith(".py") and "/" not in str(f).strip("/") or str(f).count("/")==1})
imported=[]
for name in tops[:5]:
    try:
        m=importlib.import_module(name)
        imported.append((name,[n for n in dir(m) if not n.startswith("_")][:20]))
    except Exception as e:
        imported.append((name,f"ERR {type(e).__name__}: {e}"[:200]))
assert any(isinstance(v,list) and v for _,v in imported), imported
print("PASS 10xgraph", md.version("10xgraph"), "top_level", tops, "imports", imported)
print("QUALIFICATION: import/export-inspect only; no LLM-backed graph run (needs keys)")
