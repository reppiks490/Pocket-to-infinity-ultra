import polars as pl
df=pl.DataFrame({"sym":["ES","ES","NQ"],"px":[100.0,102.0,200.0]})
out=df.group_by("sym").agg(pl.col("px").mean().alias("m")).sort("sym")
assert out["m"].to_list()==[101.0,200.0]
print("PASS polars", pl.__version__, out.rows())
