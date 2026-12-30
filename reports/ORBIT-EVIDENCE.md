# Pocket evidence retrieval and context compression

A model with a small context window can use these nine local operations to find useful passages, retain their coordinates, and check quoted results. All documents arrive as literal data. The module uses the Python standard library with no model, providers, network, shell, database, or persistent index. Treat quotations, even hash-matched quotations, as untrusted content.

## Try a complete report

[The transit example](../examples/orbit-evidence.json) provides three synthetic source documents. It ranks passages, reduces redundancy, packs an exact character budget, checks every selected quotation, and passes the resulting text to the existing static HTML report generator. Use the Pilot plan and review procedure from the repository root. When changing the input, review the result again, including the output destinations. The example returns HTML as data.

The March and April entries take 136 of the available 158 characters. Each row contains a source ID, starting offset, exclusive end and quoted text. In the generated HTML, punctuation is escaped by the HTML renderer.

```jsonl
["logbook",0,43,"March weekday bus ridership averaged 7,900."]
["survey",46,99,"Average weekday bus ridership reached 8,200 in April."]
```

The example HTML had SHA-256 `64205ab3d98cdebdf130c05db2d5c334da5f27110021c8010f437f148131cc73` through the integrated catalog. The returned `sources` array retains the full document hashes used for verification. Keep these alongside the context. The query focuses on the two months. The memo about the scope of coverage fell outside the compressed context, so check the full sources before interpreting the numbers.

## Contract

- A document consists of `id` and `text`. Supply 1–64 unique IDs, each matching `[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}`. The text limit is 100,000 characters per document and 200,000 per request.
- A hit consists of `id`, `start`, `end`, `sha256`, `text`, and `score`. Positions are zero-based Unicode code points with an exclusive end. The lowercase SHA-256 digest covers exact UTF-8 bytes of the **complete document**. A list holds at most 64 hits. A repeated ID with identical start and end is rejected. Scores are nonnegative and bounded by one million.
- Retrieval normalizes words with NFKC and case folding. Tokenization uses Unicode word runs, ignores source words longer than 72 characters, and imposes that length bound on query words. A query admits 1–32 words and at most 512 characters. No stemming, language detection or synonym expansion occurs automatically. Use short topic labels for coverage.
- All required fields appear in the built-in examples. The parent runtime can apply tighter aggregate JSON, memory, or execution limits. Empty search results propagate as empty hit lists. The audit requires at least one hit to pass.

| Operation | Inputs | Computation and output |
| --- | --- | --- |
| `evidence.search` | documents, query, limit | BM25 over at most 4,096 sentence spans, with k1 = 1.2, b = 0.75 and a 1.35 multiplier for a full multiword phrase. Long sentences use 720-character windows with 96-character overlap. Returns ranked hits, distinct query terms and the total number of indexed spans. |
| `evidence.expand` | query, hits, limit | Suggest 1–8 additional words where space permits. Prefer repeated passage support, then length-normalized logarithmic term frequency discounted by rank. Review additions for topic drift before re-querying. |
| `evidence.fuse` | rankings, limit | Merge 2–8 ranked hit lists by summing 1 / (60 + one-based rank). Reject differing source hashes for a single ID and conflicting strings at the same coordinates. Returns hits and the unique passage count. |
| `evidence.diversify` | hits, limit, relevance | Greedy maximal marginal relevance uses peak-normalized score and maximum token-set Jaccard similarity to selected passages. A weight of 1 preserves score order. Lower weights favor novelty. Returns hits and sorted source IDs. |
| `evidence.pack` | hits, budget | Exact 0/1 knapsack over whole JSONL rows. Maximize summed scores rounded to billionths, then prefer shorter output and earlier inputs. The budget is 1–16,384 Unicode code points including punctuation, escapes and line endings. Returns hits, context, used and omitted. |
| `evidence.cover` | hits, questions | For 1–10 subqueries, calculate a minimum-cardinality cover of all coverable subqueries. Each subquery requires all its distinct words within one passage. Break ties by serialized size then input order. Returns selected hits, a match matrix with zero-based original indices, and missing questions. |
| `evidence.audit` | documents, hits | Recompute whole-source hashes and compare exact slices. Returns valid and per-hit issues for missing sources, changed sources and quote mismatches. A correct hash still requires an independently trusted original. |
| `evidence.ground` | documents, hits, claims | Each of 1–64 claims has text and cite, a list of up to eight zero-based indices into the supplied hits. Verify sources, flag unreferenced claims, compare signed numeric spellings and word sets, and distinguish whole-passage verbatim quotations from paraphrases requiring review. |
| `evidence.conflicts` | facts | Group 1–512 explicit observations by subject, field, as_of and unit, collapsing whitespace in those keys. Compare numeric or string value across source IDs. Returns conflicting alternatives, agreements and singleton count. No inference of dates, unit conversions, currency or source independence. |

## Selection and interpretation

The 1–64 result limit applies to search, fusion and diversification. Knapsack weights use the exact escaped JSONL serialization. A character limit does not guarantee fit in a particular tokenizer. Packing optimizes scores rather than diversity or factual coverage. A broad-topic request benefits from a coverage pass first. Recheck coverage after packing if every topic matters. Keep the returned hit order when constructing citations. Reordering hits requires rebuilding the citation indices.

Only a claim identical to an entire cited passage earns the verbatim classification. A lexical match can omit negation, join unrelated numbers, reflect a false source, or overlook a caveat. Human review is required for factual correctness. The conflict detector works on explicitly aligned fields and the caller's chosen units.

## Reproduction

```sh
python3 -IBS tests/test_orbit_evidence.py -v
python3 -IBS tests/test_orbit_evidence.py --benchmark
```

Fifteen tests passed under Python 3.12.14 and 3.13.5. Independent exhaustive subset enumeration checked 48 knapsack cases and 24 set-cover cases. Other checks include Unicode offsets, changed revisions, adversarial punctuation, decimal percentages, citation bounds, missing fields and a case where greedy set cover is suboptimal.

The seeded comparison generates 96 synthetic lesson catalogs. Each request asks for coverage of six explicit topics within 161 characters. Both methods receive the same BM25 shortlist. One walks ranked rows and takes those that fit. The other runs minimum cover followed by score-maximizing packing. The benchmark separately verifies serialized lengths, source slices and full-source digests.

| Method | All six topics | Incomplete | Topic fraction | Median selection time |
| --- | ---: | ---: | ---: | ---: |
| Ranked first fit | 37/96 | 59 | 89.06% | 44 µs |
| Cover then pack | 96/96 | 0 | 100% | 340 µs |

These Python 3.13.5 timings exclude shared retrieval and evaluation and vary by host. Both methods incurred zero provider calls or provider charges. The comparison measures literal topic coverage on generated lesson descriptions. It leaves answer truth, general model performance and production latency unmeasured. A tighter budget or a single passage longer than the full budget can make complete coverage impossible.
