# Local-tree aihf 2.7.2, synthetic/offline: cost model + broker models only.
import importlib.metadata as md
assert md.version("aihf") == "2.7.2", md.version("aihf")
from hedge_fund.brokers.costs import TradingCosts
from hedge_fund.brokers.models import Order, Position
c = TradingCosts()
buy = c.fill_price("buy", 100.0)   # 5bps half-spread, no impact
sell = c.fill_price("sell", 100.0)
assert abs(buy - 100.05) < 1e-9 and abs(sell - 99.95) < 1e-9, (buy, sell)
assert abs(c.commission(100) - 0.5) < 1e-9
assert c.impact(0.01, 0.02) > 0
o = Order(ticker="SYN", side="buy", quantity=10, price=100.0, adv=10000.0, volatility=0.02)
assert abs(o.participation - 0.001) < 1e-12
p = Position(ticker="SYN", shares=-5)
assert p.shares == -5
print("PASS ai-hedge-fund aihf", md.version("aihf"), "buy", buy, "sell", sell, "participation", o.participation)
