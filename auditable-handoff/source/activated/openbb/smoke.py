"""Offline smoke for OpenBB 5.0.0 — import + introspect only.

No data fetch, no credentials. Run with a clean environment because
openbb_core credentials model harvests any *_API_KEY env var:
  env -i HOME=$HOME PATH=$PATH venv/bin/python smoke.py
"""
import importlib.metadata as md
import sys

print(f"python {sys.version.split()[0]}")

# Installed openbb* distributions (offline, local metadata only)
dists = sorted(
    (d.metadata["Name"], d.version)
    for d in md.distributions()
    if (d.metadata["Name"] or "").lower().startswith("openbb")
)
print(f"openbb distributions ({len(dists)}):")
for name, ver in dists:
    print(f"  {name}=={ver}")

import openbb  # noqa: E402

print(f"import openbb OK; __version__={getattr(openbb, '__version__', 'n/a')}")

obb = getattr(openbb, "obb", None)
print(f"obb object: {type(obb).__name__ if obb is not None else None}")
if obb is not None:
    # Top-level routers/extensions, introspection only — no calls that fetch.
    attrs = [a for a in dir(obb) if not a.startswith("_")]
    print(f"obb top-level attrs ({len(attrs)}): {attrs}")

# Provider / extension entry points registered locally (offline)
for group in ("openbb_provider_extension", "openbb_core_extension",
              "openbb_obbject_extension"):
    try:
        eps = md.entry_points(group=group)
    except TypeError:
        eps = md.entry_points().get(group, [])
    names = sorted(ep.name for ep in eps)
    print(f"entry_points[{group}] ({len(names)}): {names}")

print("SMOKE OK (offline, no fetch, no credentials)")
