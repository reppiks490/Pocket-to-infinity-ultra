# Reviewed original ULTRA operations and table methods

This fixed local wrapper exposes 13 existing stock, ordinary delivery, production,
shift, and charging-plan operations and 10 existing table comparison, statistical
agreement, and data quality methods. Only synthetic nonpersonal inputs are used
in verification. These are discrete mathematical models, not live dispatch, safety
guarantees, financial actions, or identity verification. Do not use for sensitive
person matching. The group-size method is not an anonymization guarantee.

The wrapper verifies the original nine modules before import and deliberately
does not register clearance, backup-site selection, link, clusters, survivorship,
thresholds, or evidence scoring. No generic executable or network dispatch.

```sh
node --disable-proto=throw --max-old-space-size=256 portable_operations/native_operations.mjs list
python -I -B portable_operations/verify_operations.py
python -I -B portable_operations/verify_operations.py --unified
```
