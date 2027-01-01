# Abstract paired projection: typed CSV
Offline Python standard library. Run `python3 -B projection_csv.py < example.json > output.csv`; compare with expected.csv. `python3 -B -m unittest -v test_projection_csv`.
Every field is canonical JSON, including null and exact rational strings; use read_rows for inert interchange, not spreadsheet evaluation. 32 summary records plus up to 32 component records; 18 columns; each cell limited to 4096 encoded characters. Missing components never imply zero; observed paired subspace is not full vector. No physical interpretation or installed host claim.
