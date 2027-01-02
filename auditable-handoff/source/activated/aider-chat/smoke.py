import importlib.metadata as md
import aider
v = md.version("aider-chat")
assert v
print("PASS aider-chat", v, getattr(aider, "__version__", ""))
