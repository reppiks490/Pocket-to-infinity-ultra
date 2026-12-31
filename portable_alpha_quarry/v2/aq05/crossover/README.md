# AQ05-V2 Williams balanced sequence design

Build ordinary synthetic classroom/material comparison orderings offline; no participant assignment or outcome data. Run Python 3.10+ standard library:

    python3 crossover.py < example.json
    python3 crossover.py --csv < example.json
    python3 test_crossover.py -v

Input JSON keys: required treatments (2–32 exact unique conservative ASCII labels, 1–48 chars, no outer whitespace), optional replicates (1–16, default 1) and seed (ASCII <=128 chars, default empty). Maximum input 64 KiB; unknown/duplicate JSON keys and nonfinite constants refused. CSV emits sequence ID, replicate and numbered periods; default JSON emits actual period and directed adjacent transition counts and diagnostics.

Construction: alternating low/high residues modulo n; all n cyclic treatment relabelings for even n, plus all n relabelings of reversed base for odd n. Each replicate has even n or odd 2n sequences. Each period contains every treatment exactly once (even) or twice (odd); every ordered unequal pair occurs exactly once (even) or twice (odd) among adjacent periods, and self transitions are zero. Replicates scale those counts. Independent test counts actual sequences rather than assuming formula. Nonempty seed deterministically relabels treatments and reorders complete sequences using SHA-256; arbitrary period shuffle is intentionally not performed. Seed is not secure or statistically validated randomization; sequence IDs describe slots rather than historical observations. No higher-order or boundary wraparound carryover guarantee, clinical studies, inference, power analysis, real-world assignment or observed effects. No network calls.

Standalone increment; no registry/host integration, deployment, or change to previous factorial/Latin-square source.
