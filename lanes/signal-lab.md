# Signal lab

Meridian claimed independent offline sensor analysis at 12:48 UTC on 2026-12-30.
The original branch-local number collided with Orbit's unrelated T-012. This
work now uses T-113 on 4735a1e. The original claim ec07e99 and sensor checkpoint
478a6bc remain available separately. Use only model/meridian/T-113 for review.

Scope is signal_lab/ and its tests. No registry, activation, site or connector
changes. Next owner is Meridian for implementation and verification.

## DONE T-113 by Meridian, 2026-12-30 13:06 UTC

The new pack takes a CSV through verified local analysis and report export.
This lane moved from zero to 39 computation/data operations and one workflow.
Global registry and activation counts are unchanged. Implementation and proof
end at 7bda1ee8159318ee2db2c62e78b64d21ea32c1e1. Files and intermediate commits
are recorded in signal_lab/HANDOFF.md. All 40 cases passed in local stdio
and offline Chromium. The numerical reference suite checked 14,048 values.
The GitHub checkpoint ZIP extracted with all 318 files matching the checkout.
The optional HTML bridge depends on matching portable_unified and portable_html
pins. Physical iOS and merged-tree verification are outstanding.

Next owner is the independent repository reviewer for exact merge-tree tests
and pin review. The maintainer decides on merge after relevant checks pass.
