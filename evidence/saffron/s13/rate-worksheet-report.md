# Exact rate worksheet report
Source: synthetic S12 worksheet, SHA-256 da45c49c3b29ffbd23e846a7312c5b65e5cd294f8ef53f125002599748075b3e
## Results
Total net quantity: 29/6 m.
Duration: 5 s.
Mean rate: 29/30 m/s.
## Calculation rows
rate_A: 5/18 m/s (1000 divided by 3600)
duration_A: 3 s (supplied)
quantity_A: 5/6 m (rate_A times duration_A)
rate_B: 2 m/s (supplied)
duration_B: 2 s (supplied)
quantity_B: 4 m (rate_B times duration_B)
total: 29/6 m (quantity_A plus quantity_B)
duration_total: 5 s (duration_A plus duration_B)
mean_rate: 29/30 m/s (total divided by duration_total)
round_first_wrong_total: 121/25 m (0.28 times duration_A plus quantity_B (wrong))
## Limitations
Fixed synthetic case. Formula definitions are text; no external worksheet execution.
The round-first counterexample is intentionally wrong, not a recommended value.
