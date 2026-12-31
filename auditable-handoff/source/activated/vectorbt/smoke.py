"""Offline synthetic smoke for vectorbt (Pocket wave 1). No network, no data download."""
import socket

# Block outbound network before importing vectorbt to prove offline operation.
_real_socket = socket.socket
class _BlockedSocket(_real_socket):
    def connect(self, *a, **k):
        raise RuntimeError("network blocked in smoke test")
    def connect_ex(self, *a, **k):
        raise RuntimeError("network blocked in smoke test")
socket.socket = _BlockedSocket

import pandas as pd
import vectorbt as vbt

# Synthetic price series: rises, dips, rises. Two round-trip trades.
close = pd.Series(
    [100.0, 102.0, 104.0, 103.0, 105.0, 110.0, 108.0, 112.0, 115.0, 114.0],
    index=pd.date_range("2026-01-01", periods=10, freq="D"),
    name="close",
)
entries = pd.Series([True, False, False, False, False, False, True, False, False, False], index=close.index)
exits = pd.Series([False, False, False, False, False, True, False, False, False, True], index=close.index)

pf = vbt.Portfolio.from_signals(close, entries, exits, init_cash=10000.0, fees=0.0, freq="1D")
total_return = float(pf.total_return())
trades = pf.trades
trade_count = int(trades.count())
final_value = float(pf.final_value())

print(f"vectorbt_version={vbt.__version__}")
print(f"input_close={list(close)}")
print(f"entries_at={[str(d.date()) for d in close.index[entries]]}")
print(f"exits_at={[str(d.date()) for d in close.index[exits]]}")
print(f"total_return={total_return:.10f}")
print(f"trade_count={trade_count}")
print(f"final_value={final_value:.4f}")

# Expected (all-in, no fees): 10000 * (110/100) * (114/108) = 11611.111...
expected_final = 10000.0 * (110.0 / 100.0) * (114.0 / 108.0)
assert trade_count == 2, trade_count
assert abs(final_value - expected_final) < 1.0, (final_value, expected_final)
assert abs(total_return - (expected_final / 10000.0 - 1.0)) < 1e-4, total_return
print("SMOKE PASS vectorbt")
