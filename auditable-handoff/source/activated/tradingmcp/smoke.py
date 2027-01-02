# Offline tool-list/construction only: import server, list registered MCP
# tools, call NONE of them (no live quotes / network).
import asyncio, importlib.metadata as md
from tradingmcp.server import mcp
assert mcp.name == "TradingMCP", mcp.name
tools = asyncio.run(mcp.list_tools())
names = sorted(t.name for t in tools)
assert len(names) >= 10, names
for expected in ("yahoo_price", "market_snapshot", "backtest_strategy",
                 "walk_forward_backtest_strategy", "smart_money_analysis"):
    assert expected in names, names
print("PASS tradingmcp", md.version("tradingmcp"), "tools", len(names), names)
