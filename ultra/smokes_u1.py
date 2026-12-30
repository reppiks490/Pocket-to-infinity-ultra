# Synthetic/offline smoke tests, authored for Wave U1. No network, no keys, no orders.
SMOKES = {}
SMOKES["databento"] = '''
import databento as db
assert str(db.Schema.MBP_10)
assert hasattr(db, "Historical") and hasattr(db, "Live")
print("PASS databento", db.__version__, db.Schema.MBP_10, db.Schema.MBO)
'''
SMOKES["hftbacktest"] = '''
import hftbacktest as h
names=[n for n in dir(h) if not n.startswith("_")]
assert len(names)>5, names
print("PASS hftbacktest", getattr(h,"__version__","?"), names[:12])
'''
SMOKES["polars"] = '''
import polars as pl
df=pl.DataFrame({"sym":["ES","ES","NQ"],"px":[100.0,102.0,200.0]})
out=df.group_by("sym").agg(pl.col("px").mean().alias("m")).sort("sym")
assert out["m"].to_list()==[101.0,200.0]
print("PASS polars", pl.__version__, out.rows())
'''
SMOKES["duckdb"] = '''
import duckdb
r=duckdb.connect().execute("select avg(x), sum(x) from (values (1.0),(2.0),(3.0)) t(x)").fetchone()
assert float(r[0])==2.0 and float(r[1])==6.0, r
print("PASS duckdb", duckdb.__version__, r)
'''
SMOKES["pyqlib"] = '''
import qlib
from qlib.config import REG_CN
assert REG_CN
print("PASS pyqlib", qlib.__version__)
'''
SMOKES["langgraph"] = '''
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
class S(TypedDict): x:int
g=StateGraph(S); g.add_node("inc", lambda s:{"x":s["x"]+1})
g.add_edge(START,"inc"); g.add_edge("inc",END)
out=g.compile().invoke({"x":41}); assert out["x"]==42
print("PASS langgraph", out)
'''
SMOKES["backtrader"] = '''
import backtrader as bt, datetime
class Feed(bt.feeds.GenericCSVData): pass
import io, os, tempfile
rows=["Date,Open,High,Low,Close,Volume,OpenInterest"]
for i in range(30):
    p=100+i; rows.append(f"2026-01-{i+1:02d},{p},{p+1},{p-1},{p},1000,0")
f=tempfile.NamedTemporaryFile("w",suffix=".csv",delete=False); f.write("\\n".join(rows)); f.close()
cerebro=bt.Cerebro(); cerebro.adddata(bt.feeds.GenericCSVData(dataname=f.name,dtformat="%Y-%m-%d"))
cerebro.broker.setcash(100000); cerebro.run()
v=cerebro.broker.getvalue(); assert v==100000, v
print("PASS backtrader", bt.__version__, "value", v)
'''
SMOKES["optuna"] = '''
import optuna
optuna.logging.set_verbosity(optuna.logging.WARNING)
st=optuna.create_study(direction="minimize")
st.optimize(lambda t:(t.suggest_float("x",-5,5)-2)**2, n_trials=30)
assert st.best_value < 1.0, st.best_value
print("PASS optuna", optuna.__version__, round(st.best_value,4), st.best_params)
'''
SMOKES["mcp"] = '''
from mcp.server import MCPServer
m=MCPServer("u1-smoke")
@m.tool()
def add(a:int,b:int)->int: return a+b
print("PASS mcp MCPServer tool registered")
'''
SMOKES["statsforecast"] = '''
import pandas as pd
from statsforecast import StatsForecast
from statsforecast.models import Naive, SeasonalNaive
df=pd.DataFrame({"unique_id":["ES"]*24,"ds":pd.date_range("2026-01-01",periods=24,freq="h"),
                 "y":[100+ (i%4) for i in range(24)]})
sf=StatsForecast(models=[Naive(),SeasonalNaive(season_length=4)],freq="h")
fc=sf.forecast(df=df,h=4)
assert len(fc)==4 and fc["Naive"].notna().all()
print("PASS statsforecast", fc[["Naive","SeasonalNaive"]].values.tolist())
'''
SMOKES["openai-agents"] = '''
from agents import Agent, function_tool
@function_tool
def add(a:int,b:int)->int: return a+b
ag=Agent(name="u1",instructions="test",tools=[add])
assert ag.name=="u1" and len(ag.tools)==1
print("PASS openai-agents Agent+tool constructed offline")
'''
SMOKES["scikit-learn"] = '''
from sklearn.ensemble import RandomForestRegressor
import numpy as np
rng=np.random.default_rng(7); X=rng.normal(size=(200,3)); y=X[:,0]*2-X[:,1]
m=RandomForestRegressor(n_estimators=20,random_state=7).fit(X,y)
s=m.score(X,y); assert s>0.8, s
import sklearn; print("PASS scikit-learn", sklearn.__version__, round(float(s),3))
'''
SMOKES["pydantic-ai"] = '''
from pydantic_ai import Agent
from pydantic_ai.models.test import TestModel
ag=Agent(TestModel(), output_type=int)
r=ag.run_sync("give a number")
assert isinstance(r.output,int)
print("PASS pydantic-ai TestModel output", r.output)
'''
SMOKES["litellm"] = '''
import litellm
assert hasattr(litellm,"completion") and hasattr(litellm,"model_cost")
print("PASS litellm", getattr(litellm,"__version__","?"), "models priced:", len(litellm.model_cost))
'''
SMOKES["cvxpy"] = '''
import cvxpy as cp, numpy as np
w=cp.Variable(3); mu=np.array([0.10,0.05,0.02])
prob=cp.Problem(cp.Maximize(mu@w),[cp.sum(w)==1,w>=0])
prob.solve(); assert prob.status in ("optimal","optimal_inaccurate")
assert abs(float(np.sum(w.value))-1)<1e-4
print("PASS cvxpy", cp.__version__, np.round(w.value,3).tolist())
'''
SMOKES["ruptures"] = '''
import numpy as np, ruptures as rpt
sig=np.concatenate([np.zeros(50),np.full(50,5.0)])+np.random.default_rng(1).normal(0,0.1,100)
bkps=rpt.Pelt(model="rbf").fit(sig).predict(pen=10)
assert any(abs(b-50)<=2 for b in bkps), bkps
print("PASS ruptures", rpt.__version__ if hasattr(rpt,"__version__") else "?", bkps)
'''
SMOKES["purgedcv"] = '''
import numpy as np, pandas as pd
from purgedcv import PurgedKFold
pred=pd.date_range("2026-01-01",periods=100,freq="h")
cv=PurgedKFold(5,prediction_times=pred,evaluation_times=pred+pd.Timedelta(hours=2),embargo_fraction=0.02)
splits=list(cv.split(np.arange(100).reshape(-1,1),np.arange(100)))
assert len(splits)==5
for tr,te in splits: assert len(set(tr)&set(te))==0 and len(te)==20
print("PASS purgedcv splits", [(len(a),len(b)) for a,b in splits])
'''
SMOKES["river"] = '''
from river import linear_model, preprocessing, metrics
model=preprocessing.StandardScaler() | linear_model.LinearRegression()
mae=metrics.MAE()
for i in range(200):
    x={"a":float(i%10),"b":float(i%3)}; y=2*x["a"]-x["b"]
    mae.update(y, model.predict_one(x)); model.learn_one(x,y)
assert mae.get() < 2.0, mae.get()
print("PASS river online MAE", round(float(mae.get()),3))
'''
SMOKES["dlt"] = '''
import dlt
@dlt.resource(name="ticks")
def ticks():
    yield {"sym":"ES","px":100.0}; yield {"sym":"NQ","px":200.0}
rows=list(ticks()); assert len(rows)==2
print("PASS dlt", dlt.__version__, rows)
'''
SMOKES["bytewax"] = '''
from bytewax.dataflow import Dataflow
import bytewax.operators as op
flow=Dataflow("u1")
s=op.input("in",flow,[1,2,3])
op.output("out",s,[])
print("PASS bytewax dataflow constructed")
'''
SMOKES["alpaca-py"] = '''
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.trading.models import Order
assert StockHistoricalDataClient and Order
import alpaca; print("PASS alpaca-py import, no client/key/order created")
'''
SMOKES["tsfresh"] = '''
import pandas as pd
from tsfresh import extract_features
from tsfresh.feature_extraction import MinimalFCParameters
df=pd.DataFrame({"id":[1]*20,"time":range(20),"v":[float(i%5) for i in range(20)]})
feats=extract_features(df,column_id="id",column_sort="time",default_fc_parameters=MinimalFCParameters(),disable_progressbar=True)
assert feats.shape[0]==1 and feats.shape[1]>=5
print("PASS tsfresh features", feats.shape)
'''
SMOKES["shap"] = '''
import shap, numpy as np
from sklearn.ensemble import RandomForestRegressor
rng=np.random.default_rng(3); X=rng.normal(size=(100,3)); y=X[:,0]*3
m=RandomForestRegressor(n_estimators=10,random_state=3).fit(X,y)
vals=shap.TreeExplainer(m).shap_values(X[:5])
assert np.asarray(vals).shape==(5,3)
print("PASS shap", shap.__version__, np.asarray(vals).shape)
'''
SMOKES["financedatabase"] = '''
import financedatabase as fd
assert hasattr(fd,"Equities") or hasattr(fd,"equities")
print("PASS financedatabase import offline")
'''
SMOKES["yfinance"] = '''
import yfinance as yf
t=yf.Ticker("ES=F")
assert t.ticker=="ES=F"
print("PASS yfinance", yf.__version__, "Ticker constructed, no fetch")
'''
