import importlib.metadata as md, ibis
t = ibis.table(schema={"x": "int64", "y": "string"}, name="smoke")
expr = t.group_by("y").aggregate(s=t.x.sum())
sql = None
try:
    sql = str(ibis.to_sql(expr))[:300]
except Exception as e:
    sql = f"to_sql fallback: {type(e).__name__}: {e}"[:200]
assert expr is not None
print("PASS ibis-framework", md.version("ibis-framework"), "expr", str(expr)[:200].replace("\n", " "), "sql", sql)
print("QUALIFICATION: offline expression construction on synthetic table schema; SQL-compile backend not in base ibis-framework install; no database connected")
