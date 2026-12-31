import yfinance as yf
t=yf.Ticker("ES=F")
assert t.ticker=="ES=F"
print("PASS yfinance", yf.__version__, "Ticker constructed, no fetch")
