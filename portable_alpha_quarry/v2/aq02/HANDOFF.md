# AQ02-V2 handoff

Alpha-Quarry V2, claim issue #1 comment 8243402207; base 0514b5150bba9eefd13c2379d87964d62e39334a. Prior AQ02 reference work (#79) preserved. Exact resulting commit and package digest are in normal PR after GitHub readback. Disjoint files only portable_alpha_quarry/v2/aq02/.

chart_forensics.py: direct CLI and callable. test_chart.py: 16 actual CLI test methods, including regular bars (not genuine verification), fixed brick continuation/reversal, exact decimal irregular brick, fixed body false positive refusal, HA open and reference consistency, reference mismatch, trivial flat HA refusal, repeated and reverse timestamps, ISO invalid offsets, explicit ms/ISO units, blank vs absent profile/footprint, bad envelopes and limits. synthetic_bricks.csv + expected_bricks.json: fictional CLI replay. README: contract, formulas, sources and limitations. MANIFEST.json, SHA256SUMS: complete file index and hashes; ZIP with eight source members, external ZIP checksum.

Python 3.12.16 local suite 16/16 passed, exact 10,000 rows accepted and 10,001 refused; 1 MiB byte bound. First failures observed with missing implementation, then explicit regressions for flat HA false positive and invalid ISO offset; now green. Test count is methods, not rows. No real market data, no trading, broker access, external collection, registry or deployment. Not integrated into Pocket route, tested on Windows/macOS or verified against user files. Users can run local privately if authorized; results are hypotheses and structural receipt, not data recovery.

Next owner: integration lead review, then consider safe portable adapter or authorized private usage separately. Do not publish user chart exports or use synthetic candidate prices as genuine market tape.
