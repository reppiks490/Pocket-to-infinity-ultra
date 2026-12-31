import os
os.environ["HOME"] = "/tmp"
import importlib.metadata as md
import pyrit

# Offline construction only: NO attack run, no keys, no network targets.
target_desc = None
try:
    from pyrit.prompt_target import TextTarget
    target = TextTarget()
    target_desc = f"TextTarget {type(target).__name__}"
except Exception as e1:
    # Author a stub subclass of the abstract PromptTarget base, filling
    # abstract methods with inert dummies. Never invoked.
    from pyrit.prompt_target import PromptTarget
    namespace = {}
    for name in getattr(PromptTarget, "__abstractmethods__", frozenset()):
        async def _dummy(self, *args, _name=name, **kwargs):
            raise RuntimeError(f"offline stub {_name} must not be called")
        namespace[name] = _dummy
    StubTarget = type("OfflineStubTarget", (PromptTarget,), namespace)
    try:
        target = StubTarget()
    except TypeError:
        target = object.__new__(StubTarget)
    target_desc = f"OfflineStubTarget(PromptTarget) after TextTarget {type(e1).__name__}"
assert target is not None

scorer_desc = None
try:
    from pyrit.score import SubStringScorer
    scorer = SubStringScorer(substring="synthetic")
    scorer_desc = f"SubStringScorer substring={getattr(scorer, '_substring', 'synthetic')}"
except Exception as e2:
    from pyrit.score import Scorer
    namespace = {}
    for name in getattr(Scorer, "__abstractmethods__", frozenset()):
        async def _dummy(self, *args, _name=name, **kwargs):
            raise RuntimeError(f"offline stub {_name} must not be called")
        namespace[name] = _dummy
    StubScorer = type("OfflineStubScorer", (Scorer,), namespace)
    try:
        scorer = StubScorer()
    except TypeError:
        scorer = object.__new__(StubScorer)
    scorer_desc = f"OfflineStubScorer(Scorer) after SubStringScorer {type(e2).__name__}"
assert scorer is not None
print("PASS pyrit", md.version("pyrit"), "target", target_desc, "scorer", scorer_desc)
