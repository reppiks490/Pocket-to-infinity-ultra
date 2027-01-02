import importlib.metadata as md
import zipline
exports = [n for n in dir(zipline) if not n.startswith("_")]
assert exports, "no exports"
print("PASS zipline-reloaded", md.version("zipline-reloaded"), "exports", exports[:30])
print("QUALIFICATION: import/export-inspect only; backtest needs ingested data bundle, none ingested, no trading")
