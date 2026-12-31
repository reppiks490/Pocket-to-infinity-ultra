# AQ05 V2 resolvable incomplete block design

Ordinary synthetic classroom/material design where a full treatment set exceeds each block capacity. Standard library Python 3.10+:

    python3 -I -B incomplete_block.py < example.json
    python3 -I -B incomplete_block.py --csv < example.json
    python3 -I -B test_incomplete_block.py -v

Explicit order p in {2,3,5,7,11,13}, exactly p² distinct conservative ASCII treatment labels (1–48 chars, no surrounding spaces), optional ASCII seed <=128 chars. Prime orders only; no arbitrary BIBD feasibility solver, no prime-power construction for composite order. At most 64 KiB input; duplicate JSON keys, unknown fields and malformed/NaN refused. Each affine plane point (x,y) over integers modulo prime p is relabeled as one treatment. Lines x=b and y=m*x+b generate p(p+1) distinct p-member blocks. Each direction is one of p+1 parallel classes, each partitioning all p² treatments into p disjoint blocks. Any two distinct points determine exactly one line, so every unordered treatment pair shares precisely one block. Actual generated coverage is verified rather than assuming formula. Parameters v=p², b=p(p+1), r=p+1, k=p, lambda=1. p=13 supports 169 treatments and 182 blocks; 14,196 distinct pairs. Unlike full factorial complete blocks or sequence designs, no block contains all treatments. JSON diagnostics and CSV block worksheet. Optional SHA-256 deterministic seed relabels treatments and reorders whole classes/blocks, preserving balance. Seed not certified randomization, no temporal/carryover guarantee, no clinical studies, real allocation, inference/power or outcomes. No live inputs, registry or deployment.
