# Original ULTRA quantitative tools through one Pocket connection

The 15 existing `ultra.calculus.*` and 10 existing `ultra.validation.*`
operations can now be called through the unified local MCP. This is reuse of
reviewed original ULTRA source, not 25 newly invented mathematical algorithms.

The fixed wrapper imports only the original numeric engine, calculus and
validation packs and their reviewed static dependency files. Exact source pins
are checked before importing. No general host, workflows, registry dispatch,
provider, arbitrary code execution, or network access. Expressions use the
original bounded arithmetic grammar (not JavaScript evaluation).

```sh
node --disable-proto=throw --max-old-space-size=256 portable_math/native_math.mjs list
python -I -B portable_math/verify_math.py
python -I -B portable_math/verify_math.py --unified
```

The result includes the original validated numerical output and input/result
hashes, including file hashes where a static SVG artifact is returned.
Numerical methods are bounded estimates where applicable, not guarantees;
forecast evaluation uses supplied synthetic or caller-owned data, not live
quotes, trading actions or advice. Use the unified local Python MCP endpoint
for strict JSON envelope validation and per-call process time limits.
