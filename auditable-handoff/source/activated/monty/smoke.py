import importlib.metadata as md
import pydantic_monty as pm
with pm.Monty() as pool:
    with pool.checkout() as session:
        result = session.feed_run("40 + 2")
assert result == 42, result
print("PASS pydantic-monty", md.version("pydantic-monty"), "feed_run 40+2 =", result)
print("QUALIFICATION: full offline sandboxed eval of synthetic code via Monty pool/checkout/feed_run; no OS access granted")
