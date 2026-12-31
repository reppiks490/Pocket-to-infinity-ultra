from importlib.metadata import version
from datafusion import SessionContext
ctx = SessionContext()
batches = ctx.sql(
    "SELECT sym, AVG(px) AS m FROM (VALUES ('ES',100.0),('ES',102.0),('NQ',200.0)) "
    "AS t(sym,px) GROUP BY sym ORDER BY sym"
).collect()
data = [r for b in batches for r in b.to_pylist()]
assert data == [{"sym": "ES", "m": 101.0}, {"sym": "NQ", "m": 200.0}], data
print("PASS datafusion", version("datafusion"), data)
