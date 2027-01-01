# Exact abstract category partition
Compare two lists of disjoint half-open labeled intervals on a specified positive rational domain. Empty gaps remain unknown; same labels count as match only when both are present. Return exact category widths and conditional agreement on joint known coverage; no implied truth or physical/time interpretation. Up to 32 per side, 129 atomic intervals, simple ASCII IDs and bounded rational strings. Touching intervals allowed, overlap within one side refused.

Run `python3 -B category_partition.py < example.json`; test `python3 -B -m unittest -v test_category_partition`. Standard library only. S02 can display the category lengths if they fit its own input rational bound; otherwise explicit refusal rather than loss.
