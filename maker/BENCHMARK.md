# How many stock bars would these orders need?

Across **38 synthetic orders for 896 pieces**, Maker and first-fit decreasing each used 467 bars. Cutting in order with next fit used 549. At the assumed prices, both sorted approaches reduced purchases by **$4,025.15**. Maker spent longer planning and produced more short waste than next fit.

[The complete evidence](evidence/stock.json) includes all orders, three sets of measurements per order, reproducibility checks, cut patterns for a six-kit example, and nine timing samples per method. [The source](tests/stock_bench.mjs) uses Node built-ins and the local Maker engine.

## Results

| Measure | Next fit | First-fit decreasing | Maker `shop.bars` |
| --- | ---: | ---: | ---: |
| Valid orders completed | 38/38 | 38/38 | 38/38 |
| Required bars | 549 | 467 | 467 |
| Assumed purchases | $25,168.15 | $21,143.00 | $21,143.00 |
| Purchased length | 2,420.400 m | 2,031.000 m | 2,031.000 m |
| Finished length | 1,708.266 m | 1,708.266 m | 1,708.266 m |
| Net utilization | 70.578% | 84.110% | 84.110% |
| Length outside finished pieces | 712.134 m | 322.734 m | 322.734 m |
| Offcuts at least 300 mm | 693.0903 m | 293.0462 m | 293.4543 m |
| Trim, kerf and shorter offcuts | 19.0437 m | 29.6878 m | 29.2797 m |
| Independently verified minimum bar counts | 12/19 | 19/19 | 19/19 |
| Median time for all 38 orders | 4.534 ms | 5.292 ms | 110.706 ms |

Maker purchased fewer bars on 25 orders and tied next fit on 13. **First-fit decreasing matched Maker on all 38 orders.** For this workload, the simpler sorted method provided the same purchase savings at a lower computation time. Maker also returned a lower bound and an explicit flag for whether the search proved the minimum.

The waste measure depends on whether a warehouse can reuse offcuts. Crediting lengths of 300 mm or more as potentially reusable leaves Maker with **10.236 m more short waste** than next fit. This comparison models each order separately and gives no resale credit. An inventory that carries leftovers across orders could produce a different purchasing decision.

## A six-kit rail order

Each kit needs a 1,770 mm rail and a 1,216 mm crosspiece. The assumed 3,000 mm stock costs $35.45 per bar. Allow 5 mm trim at each end and 3.2 mm kerf between pieces.

```sh
node maker/cli.mjs call shop.bars <<'JSON'
{
  "length":3000,
  "trim":5,
  "kerf":3.2,
  "pieces":[
    {"name":"Long rail","length":1770,"quantity":6},
    {"name":"Cross rail","length":1216,"quantity":6}
  ]
}
JSON
```

The sorted planners put one of each on every bar. A cut starts at 5 mm and the second starts at 1,778.2 mm. The remaining offcut is 0.8 mm after the end trim. The six bars cost $212.70. Next fit encounters all the long rails first and closes a bar whenever the next piece fails to fit. It uses nine bars costing $319.05. With the same order entered as six alternating pairs, next fit also uses six bars. The input sequence matters.

## Where search changes a decision

A separate deliberately difficult example illustrates what the search adds. It is excluded from purchase totals and timings. On a 3,000 mm bar with 1.5 mm trim at each end and 3 mm kerf, ask for lengths 1,797, 1,497, 897 and three 597 mm pieces. Both greedy methods open three bars. Maker uses two, the independently computed minimum.

| Bar | Finished lengths | Kerf | End trim | Leftover |
| --- | --- | ---: | ---: | ---: |
| 1 | 1,797 + 597 + 597 mm | 6 mm | 3 mm | 0 mm |
| 2 | 1,497 + 897 + 597 mm | 6 mm | 3 mm | 0 mm |

Maker starts with best-fit decreasing and searches for a smaller feasible count. A 50,000-node budget limits the search. Four scored orders exhausted that budget. They produced checked, feasible plans with `proven: false`. Their minimum counts remain unresolved.

| Order | Lower bound | Planned bars |
| --- | ---: | ---: |
| search limit | 10 | 11 |
| rack 9 | 11 | 12 |
| batch 1 | 30 | 34 |
| batch 4 | 33 | 37 |

## Reproduce and interpret

Run from the repository root with Node 22 or newer. The check regenerates the orders and verifies every deterministic result against the saved evidence. The second command emits a fresh JSON report including elapsed times.

```sh
node maker/tests/stock_bench.mjs --check
node maker/tests/stock_bench.mjs
```

The input set includes four fixed controls, 16 small trim orders on 2.4 m bars at $22.15, 12 mixed rack orders on 3 m bars at $35.45 and six bulk orders on 6 m bars at $59.90. Fixed controls cover an exact fit, grouped and interleaved rail kits, and a scaled search-limit fixture. The generated orders use seed 170115. The assumed prices are USD purchase costs per whole bar. All methods share the same stock availability, trim, kerf and quantities.

- Next fit places the next requested piece on the current bar or opens another. First-fit decreasing sorts by descending length and checks every open bar in order.
- A separate checker replays every cut in integer micrometers. It verifies unique piece identities and quantities, offsets, kerf, end margins, offcuts, total material balance and utilization. The checker caught four deliberately corrupted plans.
- All three methods rejected nine invalid inputs each, including oversized parts, duplicate names, excessive quantity, invalid precision and extra fields. There were zero failures on valid orders. The benchmark stops on any failed assertion.
- For the 19 orders with 12 pieces or fewer, a separate subset dynamic program finds the minimum count by considering every possible final piece. It retains the minimum number of bars per subset, breaking ties in favor of a smaller load on the last bar.
- Timings were collected on Linux x64 with Node 24.22.3 in a scrubbed, network-isolated process. After a warm-up, nine passes rotated the method order. Times include JavaScript planning and schema validation. Maker also runs its normal dispatch and byte-limit checks. Process startup, independent verification and file I/O are excluded. Hardware and concurrent work affect the measurements.

This is a local planning benchmark on synthetic requests. It measures no AI model performance, field results, supplier pricing, labor, defect allowances, cutting time or machine setup. Its results apply to a single bar length per order.
