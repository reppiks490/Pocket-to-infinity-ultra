import os
from importlib.metadata import version
# Scrubbed env: no provider keys may be present for this offline smoke.
assert "OPENAI_API_KEY" not in os.environ
import mem0
from mem0 import Memory
try:
    from mem0.configs.base import MemoryConfig
except ImportError:
    from mem0 import MemoryConfig
# Config-object construction only: Memory() would init LLM/embedder/vector
# store (keys/network), so it is deliberately NOT constructed here.
cfg = MemoryConfig()
fields = getattr(cfg, "model_fields", None) or getattr(cfg, "__fields__", {})
assert fields, cfg
assert callable(Memory)
print("PASS mem0ai", version("mem0ai"), "Memory class importable, MemoryConfig fields",
      sorted(fields), "no Memory() constructed, no keys, no network")
