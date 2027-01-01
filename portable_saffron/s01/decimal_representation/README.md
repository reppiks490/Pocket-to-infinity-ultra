# Exact decimal representability
Audit whether exact rational tokens have a finite decimal representation, the minimum number of decimal places, and whether the declared 0–40 place budget represents each exactly. Nonterminating values stay rational; no silent rounding. Max 128 values, ASCII rational tokens bounded to 12 integer/fractional digits per field. Input formatting/trailing zeros do not establish measurement precision.

Run `python3 -B decimal_representation.py <example.json` or `python3 -B -m unittest -v`. Ordinary abstract numbers only, not physical or financial conclusions. Standard library. Standalone isolated execution, not installed host.
