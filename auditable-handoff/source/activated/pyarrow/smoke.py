import pyarrow as pa
t = pa.table({"sym": ["ES", "ES", "NQ"], "px": [100.0, 102.0, 200.0]})
sink = pa.BufferOutputStream()
with pa.ipc.new_stream(sink, t.schema) as w:
    w.write_table(t)
t2 = pa.ipc.open_stream(sink.getvalue()).read_all()
assert t2.equals(t), t2
assert t2.column("px").to_pylist() == [100.0, 102.0, 200.0]
agg = t.group_by("sym").aggregate([("px", "mean")]).sort_by("sym")
assert agg.column("px_mean").to_pylist() == [101.0, 200.0], agg
print("PASS pyarrow", pa.__version__, "ipc roundtrip rows", t2.num_rows,
      "group means", agg.column("px_mean").to_pylist())
