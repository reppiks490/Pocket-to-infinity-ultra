import backtrader as bt, datetime
class Feed(bt.feeds.GenericCSVData): pass
import io, os, tempfile
rows=["Date,Open,High,Low,Close,Volume,OpenInterest"]
for i in range(30):
    p=100+i; rows.append(f"2026-01-{i+1:02d},{p},{p+1},{p-1},{p},1000,0")
f=tempfile.NamedTemporaryFile("w",suffix=".csv",delete=False); f.write("\n".join(rows)); f.close()
cerebro=bt.Cerebro(); cerebro.adddata(bt.feeds.GenericCSVData(dataname=f.name,dtformat="%Y-%m-%d"))
cerebro.broker.setcash(100000); cerebro.run()
v=cerebro.broker.getvalue(); assert v==100000, v
print("PASS backtrader", bt.__version__, "value", v)
