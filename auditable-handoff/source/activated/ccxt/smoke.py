"""Offline smoke for ccxt: no keys, no network, no orders.
Instantiates an exchange class and parses fixture ticker/market structures
using ccxt's own safe_* parsing helpers."""
import json
import ccxt

print("ccxt_version:", ccxt.__version__)
print("exchanges_count:", len(ccxt.exchanges))

ex = ccxt.binance({"enableRateLimit": True})
assert ex.apiKey is None and ex.secret is None, "credentials must be unset"
print("exchange_id:", ex.id, "name:", ex.name)
print("has_fetchTicker:", ex.has.get("fetchTicker"), "has_createOrder:", ex.has.get("createOrder"))

# Fixture market structure (ccxt unified market shape), parsed/validated offline
market = {
    "id": "BTCUSDT", "symbol": "BTC/USDT", "base": "BTC", "quote": "USDT",
    "active": True, "type": "spot", "spot": True,
    "precision": {"amount": 8, "price": 2},
    "limits": {"amount": {"min": 0.00001, "max": None},
               "price": {"min": 0.01, "max": None},
               "cost": {"min": 5.0, "max": None}},
}
ex.set_markets([market])
assert ex.market("BTC/USDT")["id"] == "BTCUSDT"
print("market_parsed:", ex.market("BTC/USDT")["symbol"], ex.market("BTC/USDT")["precision"])

# Fixture raw ticker -> unified parse via exchange's parse_ticker (offline)
raw = {"symbol": "BTCUSDT", "lastPrice": "100000.50", "bidPrice": "99999.00",
       "askPrice": "100001.00", "highPrice": "101000.00", "lowPrice": "99000.00",
       "openPrice": "99500.00", "volume": "1234.5", "quoteVolume": "123450000.0",
       "priceChangePercent": "0.503", "closeTime": 1767225600000}
ticker = ex.parse_ticker(raw, market)
print("ticker_parsed:", json.dumps({k: ticker[k] for k in
      ("symbol", "last", "bid", "ask", "high", "low", "baseVolume", "percentage")}, sort_keys=True))
assert ticker["symbol"] == "BTC/USDT"
assert abs(ticker["last"] - 100000.50) < 1e-9
assert ticker["bid"] < ticker["ask"]
print("SMOKE PASS ccxt offline, no network/keys/orders")
