import dlt
@dlt.resource(name="ticks")
def ticks():
    yield {"sym":"ES","px":100.0}; yield {"sym":"NQ","px":200.0}
rows=list(ticks()); assert len(rows)==2
print("PASS dlt", dlt.__version__, rows)
