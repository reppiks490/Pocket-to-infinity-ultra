# Explicit anchor coverage worksheet

Input is caller-supplied notes and literal anchored tag claims with source SHA-256 and exact codepoint offsets. The reviewed upstream index verifies all inputs. This companion adds note-by-tag anchor count matrix, supplied-note fraction per tag, note body state (empty / whitespace / text), exact codepoint and UTF-8 byte length, and full anchored index. Zero means **no supplied anchor**, not absence of a topic, and repeated anchors are distinct from notes with any anchor. Case and Unicode literal identity preserved; no normalization, inferred tagging, semantic inference, or authentication. Source bodies not reproduced beyond provided literal anchors.

Python 3.12 standard library: `python3 tag_coverage.py < example.json`; `python3 -m unittest test_tag_coverage.py`. Bounds 64 notes, 64 distinct tags, 256 anchors; 4096 matrix cells. Exact v17 source pinned, synthetic examples only. No installed host or deployment.
