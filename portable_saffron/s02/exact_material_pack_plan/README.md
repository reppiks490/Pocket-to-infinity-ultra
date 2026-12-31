# Exact material pack planner
Bounded offline arithmetic for same-unit caller-supplied material quantities: per-batch requirement, integer batch count (0–100000), already available quantity, and positive indivisible package quantity. Input decimal strings (30 major and 30 fractional digits); never float. Required = per_batch × batches, shortfall = max(0,required−available), whole pack count = ceiling(shortfall/pack_size), remaining = available + pack count × pack_size − required. All quantities are exact rational strings, no silent rounding, no unit inference. Counts are planning estimates, not orders, purchasing, price comparisons or financial advice; no external services.

`python3 -B pack_plan.py < example.json`
`python3 -B test_pack_plan.py -v`

Example: 5 required, 0.4 on hand, pack 0.3 → 16 whole packages cover the 4.6 shortfall, 0.2 remains. Exact integer boundary and tiny excess checked. Synthetic/authorized non-sensitive inputs only.
