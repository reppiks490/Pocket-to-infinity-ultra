from bytewax.dataflow import Dataflow
import bytewax.operators as op
flow=Dataflow("u1")
s=op.input("in",flow,[1,2,3])
op.output("out",s,[])
print("PASS bytewax dataflow constructed")
