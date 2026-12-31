# AQ12 V3-B · Explicit review staleness across two evidence-manual editions

Fixed offline synthetic review overlay over the exact reviewed V3-A audit manual and compiler. Input schema AQ12-V3-B-review-staleness-1: old and new use unchanged V3-A edition schema; reviews are explicit caller declarations {claim_id,claim_sha256,reference_index,reference_sha256,evidence_sha256,disposition}. Canonical SHA-256 sorted compact ASCII JSON binds whole old authored claim and its exact reference ordinal/identity; exact receipt SHA separately bound. Baseline must be linked and valid; stale/invalid/duplicate baseline review refused. Disposition acknowledged or needs_followup, never means factual support or approval. Input max 2MiB, 160 reviews, previous V3-A bounds.

```
python -B review_staleness.py < example.json
python -B test_staleness.py
sha256sum -c SHA256SUMS
```

Same-ID changed exact receipt digest makes previously reviewed dependent references stale, even if projected content unchanged; projection differences are distinguished separately. An explicitly referenced new ID with same exact type/hash as removed old ID is identical-receipt relabel, still requiring review because authored reference changed. Multiple matching new IDs are listed and no candidate chosen. Any change in complete authored claim (including a different reference ordinal/digest or statement) makes all previously reviewed dependent assertions require re-review; exact unchanged valid binding retains historical acknowledgement/followup only, not a new approval. Removed reviews retained as historical; introduced references unreviewed. If expected digest no longer matches current valid receipt, underlying reference is unresolved, not silently corrected. All original old/new V3-A manual and receipt ledgers preserved as output; apply=false always, no automatic repair or review migration. New static review manual is compiled from explicit statuses, with exact current internal links only and HTML-escaped labels.

Synthetic example: same-ID byte-only receipt change and exact identical receipt relabel both require re-review; unchanged third historical acknowledgement, removed reference historical, new reference unreviewed. Independent claim and receipt digest, multi-ref dependency, changed projection, duplicate ID candidates, invalid/missing references, stale baseline and pin tamper tests. No actual binding source authentication, source rights, inferred evidence truth, active redirect, browser/AT, integration or deployment.
