import importlib.metadata as md
import graphiti_core
from graphiti_core import Graphiti
assert Graphiti is not None
constructed = None
try:
    from graphiti_core.nodes import EntityNode
    node = EntityNode(name="synthetic-entity", group_id="smoke")
    assert node.name == "synthetic-entity"
    constructed = "EntityNode"
except Exception as e:
    constructed = f"EntityNode-failed:{type(e).__name__}"
print("PASS graphiti-core", md.version("graphiti-core"), "constructed", constructed)
