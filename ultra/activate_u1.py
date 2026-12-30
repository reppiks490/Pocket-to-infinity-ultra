#!/usr/bin/env python3
"""Wave U1 activation: isolated venv, wheel-only pip, pinned freeze, sandboxed offline smoke.
No keys, no orders, no live trading. Registry flip is a separate step after PASS."""
import json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from smokes_u1 import SMOKES
ROOT=Path.home()/"workspace/pocket-to-infinity"
# (artifact slug, activated dir, pip package, smoke key)
ITEMS=[
 ("databento/databento-python","databento","databento","databento"),
 ("nkaz001/hftbacktest","hftbacktest","hftbacktest","hftbacktest"),
 ("pola-rs/polars","polars","polars","polars"),
 ("duckdb/duckdb","duckdb","duckdb","duckdb"),
 ("microsoft/qlib","pyqlib","pyqlib","pyqlib"),
 ("langchain-ai/langgraph","langgraph","langgraph","langgraph"),
 ("mementum/backtrader","backtrader","backtrader","backtrader"),
 ("optuna/optuna","optuna","optuna","optuna"),
 ("modelcontextprotocol/python-sdk","mcp","mcp","mcp"),
 ("nixtla/statsforecast","statsforecast","statsforecast","statsforecast"),
 ("openai/openai-agents-python","openai-agents","openai-agents","openai-agents"),
 ("scikit-learn/scikit-learn","scikit-learn","scikit-learn","scikit-learn"),
 ("pydantic/pydantic-ai","pydantic-ai","pydantic-ai","pydantic-ai"),
 ("berriai/litellm","litellm","litellm","litellm"),
 ("cvxpy/cvxpy","cvxpy","cvxpy","cvxpy"),
 ("deepcharles/ruptures","ruptures","ruptures","ruptures"),
 ("landtml/purgedcv","purgedcv","purgedcv","purgedcv"),
 ("online-ml/river","river","river","river"),
 ("dlt-hub/dlt","dlt","dlt","dlt"),
 ("bytewax/bytewax","bytewax","bytewax","bytewax"),
 ("alpacahq/alpaca-py","alpaca-py","alpaca-py","alpaca-py"),
 ("blue-yonder/tsfresh","tsfresh","tsfresh","tsfresh"),
 ("shap/shap","shap","shap","shap"),
 ("jerbouma/financedatabase","financedatabase","financedatabase","financedatabase"),
 ("ranaroussi/yfinance","yfinance","yfinance","yfinance"),
]
def run(cmd,timeout,env=None):
    env=dict(os.environ); env["TMPDIR"]=str(ROOT/"ultra/tmp")
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=timeout,env=env)
    return p.returncode,(p.stdout+p.stderr)[-3000:]
def one(item):
    slug,dirname,pkg,smoke=item; t0=time.time()
    base=ROOT/"activated"/dirname; venv=base/"venv"; base.mkdir(parents=True,exist_ok=True)
    res=dict(artifact=slug,dir=dirname,package=pkg,status="fail",stage="venv")
    try:
        if not (venv/"bin/python").exists():
            rc,out=run([sys.executable,"-m","venv",str(venv)],300)
            if rc: res["error"]=out; return res
        res["stage"]="pip_install_wheel_only"
        rc,out=run([str(venv/"bin/pip"),"install","--only-binary=:all:",
                    "--disable-pip-version-check","-q",pkg],900)
        if rc: res["error"]=out; return res
        rc,freeze=run([str(venv/"bin/pip"),"freeze"],120)
        (base/"requirements.lock.txt").write_text(freeze)
        res["pinned"]=[l for l in freeze.splitlines() if l.lower().startswith(pkg.lower().replace("_","-")) or l.lower().startswith(pkg.lower())]
        smoke_path=base/"smoke.py"; smoke_path.write_text(SMOKES[smoke].strip()+"\n")
        res["stage"]="smoke_sandboxed_offline"
        rc,out=run(["/opt/hatch/bin/run-sandboxed","--input",str(venv),"--input",str(smoke_path),
                    "--",str(venv/"bin/python"),"-B",str(smoke_path)],300)
        res["smoke_output"]=out.strip()[-1500:]; res["smoke_sandboxed"]=True
        if rc or "PASS" not in out:
            res["error"]=out; return res
        res["status"]="pass"; res["stage"]="done"
    except subprocess.TimeoutExpired as e:
        res["error"]=f"timeout at {res['stage']}"
    except Exception as e:
        res["error"]=repr(e)
    res["seconds"]=round(time.time()-t0,1)
    return res
def main():
    only=sys.argv[1:] or None
    items=[i for i in ITEMS if not only or i[1] in only]
    results=[]
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs={ex.submit(one,i):i for i in items}
        for f in as_completed(futs):
            r=f.result(); results.append(r)
            print(r["status"].upper(),r["dir"],r.get("pinned"),r.get("smoke_output","")[:160].replace("\n"," "),
                  (r.get("error","")[:300].replace("\n"," ") if r["status"]!="pass" else ""),flush=True)
    out=ROOT/"ultra/wave-u1-results.json"
    prev=json.loads(out.read_text()) if out.exists() and only else []
    merged={r["dir"]:r for r in prev}; merged.update({r["dir"]:r for r in results})
    out.write_text(json.dumps(sorted(merged.values(),key=lambda r:r["dir"]),indent=1))
    print("PASS",sum(r["status"]=="pass" for r in results),"/",len(results))
if __name__=="__main__": main()
