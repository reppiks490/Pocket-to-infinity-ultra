import databento as db
assert str(db.Schema.MBP_10)
assert hasattr(db, "Historical") and hasattr(db, "Live")
print("PASS databento", db.__version__, db.Schema.MBP_10, db.Schema.MBO)
