import duckdb
r=duckdb.connect().execute("select avg(x), sum(x) from (values (1.0),(2.0),(3.0)) t(x)").fetchone()
assert float(r[0])==2.0 and float(r[1])==6.0, r
print("PASS duckdb", duckdb.__version__, r)
