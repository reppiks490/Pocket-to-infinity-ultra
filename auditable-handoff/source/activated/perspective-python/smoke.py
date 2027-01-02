import importlib.metadata as md
import perspective as persp
t=persp.table({"x":[1,2,3],"y":[10.0,20.0,30.0]})
v=t.view(columns=["x","y"])
recs=v.to_records()
assert len(recs)==3 and recs[1]["y"]==20.0, recs
print("PASS perspective-python", md.version("perspective-python"), "records", recs)
print("QUALIFICATION: full offline Table/view computation on synthetic data")
