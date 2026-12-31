# AQ17-V2 handoff

Alpha-Quarry broad V2 PR #87; issue #1 claim comment 8243546481. Starting main 69ca61a43e267439fd10e0c803a3908a2ca6eb5f. Unique module under portable_alpha_quarry/v2/aq17 only. Resulting exact commit/ZIP digest in normal PR after remote readback.

media_timing.py CLI + callable, README input/algorithm/limits, test_timing.py 13 test methods, synthetic_timeline.json and expected_timeline.json fictional sample and reproducible expected output, MANIFEST.json/SHA256SUMS exact file index. Source ZIP eight members plus separate ZIP hash.

Python 3.12.16 actual CLI 13/13 methods pass: integer frame→exact seconds at 30000/1001, 18-cue cumulative drift, signed floor/ceil/nearest-even ties, overlap/gaps/order/reversal/negative/zero, collapse, 121 synthetic segments (242 independently computed endpoint positions and residuals, integer quotient oracle), independent discrete union coverage/overlap/gap oracle, 360 prime-denominator arithmetic-limit refusal, 500 rows accepted/501 refused, malformed envelopes and exact replay. Observed initial red and second red for missing drift seconds and union change before implementing. No media inputs, data retrieval, site, provider or registry modification. No Windows/macOS execution or hosted integration test.

Next: shared integration lead independent review before choosing a safe metadata-only portable binding. Do not conflate counts, source authentication, rendered caption accessibility or actual playback. Preserve original source and exact checked fixture output; no arbitrary media or text ingestion through this endpoint.
