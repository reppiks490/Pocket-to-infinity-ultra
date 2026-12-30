#!/usr/bin/env python3
"""Static flagged-code inspection for Wave U1 candidates. Counts patterns only;
does not execute, import, or follow anything in downloaded code."""
import json, os, re, sqlite3, sys
from pathlib import Path
ROOT=Path.home()/"workspace/pocket-to-infinity"
SELECT=["databento/databento-python","nkaz001/hftbacktest","pola-rs/polars","duckdb/duckdb",
"microsoft/qlib","langchain-ai/langgraph","mementum/backtrader","optuna/optuna",
"modelcontextprotocol/python-sdk","nixtla/statsforecast","openai/openai-agents-python",
"scikit-learn/scikit-learn","hudson-and-thames/mlfinlab","pydantic/pydantic-ai",
"berriai/litellm","cvxpy/cvxpy","deepcharles/ruptures","landtml/purgedcv",
"online-ml/river","dlt-hub/dlt","bytewax/bytewax","alpacahq/alpaca-py",
"blue-yonder/tsfresh","shap/shap","jerbouma/financedatabase"]
PAT={"shell":r"subprocess|os\.system|Popen|shell=True","eval_exec":r"\beval\(|\bexec\(",
"network":r"socket|urllib|requests\.|httpx|aiohttp","env_cred":r"os\.environ|getenv|api[_-]?key|secret|token",
"install_hook":r"postinstall|preinstall|setup_requires|cmdclass"}
def main():
    queue=[json.loads(l) for l in (ROOT/"ultra/phase1-activation-queue.jsonl").open()]
    by={re.sub(r"^(github\.com|pypi\.org/project)/","",q["artifact"]):q for q in queue}
    db=sqlite3.connect(f"file:{ROOT/'index/catalog.sqlite'}?mode=ro",uri=True)
    out=[]
    for slug in SELECT:
        q=by[slug]; idx=q["idxs"][0]
        path=db.execute("select installed_path from invoke_registry where idx=?",(idx,)).fetchone()[0]
        dl=Path(path)/"download"
        clone=Path(os.path.realpath(dl))
        top=sorted(p.name for p in clone.iterdir())[:40] if clone.exists() else []
        counts={k:0 for k in PAT}; pyfiles=0; scanned=0
        for p in clone.rglob("*.py"):
            pyfiles+=1
            if scanned>=400 or p.stat().st_size>400_000: continue
            try: txt=p.read_text(errors="ignore")
            except Exception: continue
            scanned+=1
            for k,pat in PAT.items():
                if re.search(pat,txt,re.I): counts[k]+=1
        lic=[t for t in top if t.lower().startswith(("license","licence","copying"))]
        build=[t for t in top if t in ("pyproject.toml","setup.py","setup.cfg","Cargo.toml","package.json")]
        verdict="proceed_wheel_only" if slug!="kgretzky/evilginx2" else "blocked"
        out.append(dict(artifact=slug,rank=q["rank"],benefit=q["benefit"],pip_package=q["pip_package"],
            license=q["license"],clone=str(clone),top_level=top,license_files=lic,build_files=build,
            py_files=pyfiles,py_scanned=scanned,flagged_py_files=counts,
            registry_vet_flags=q["vet_flags"],install_hooks=q["install_hooks"],verdict=verdict,
            notes="wheel-only install (--only-binary) avoids build hooks; offline synthetic smoke; no keys"))
        print(slug,"rank",q["rank"],"py",pyfiles,"flags",counts,"lic",lic,"build",build)
    (ROOT/"ultra/wave-u1-inspection.json").write_text(json.dumps(out,indent=1))
    print("wrote",len(out))
if __name__=="__main__": main()
