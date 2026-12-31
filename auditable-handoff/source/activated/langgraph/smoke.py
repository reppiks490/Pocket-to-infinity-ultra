from typing import TypedDict
from langgraph.graph import StateGraph, START, END
class S(TypedDict): x:int
g=StateGraph(S); g.add_node("inc", lambda s:{"x":s["x"]+1})
g.add_edge(START,"inc"); g.add_edge("inc",END)
out=g.compile().invoke({"x":41}); assert out["x"]==42
print("PASS langgraph", out)
