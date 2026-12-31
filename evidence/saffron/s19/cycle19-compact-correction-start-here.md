# Saffron compact coverage adapter — correction
This small replacement fixes two formerly accepted input shapes that cannot come from the source producer: a span ID reappearing after ending, and over 64 distinct IDs across rows. It supersedes the compact coverage adapter in the previously sent five-tool delta. Other tools are unchanged. Do not merge automatically.
 
Run from this extracted directory:
- python3 verify_capsule.py
- python3 compact_coverage.py < example-input.json > output.json
 
The verifier checks exact manifest/file SHA-256, 12 subprocess unit tests, the original sample, four reviewed CLI stages, the independent Node oracle, and exact worksheet bytes. Python 3.12.16 and Node 24.24.0 were used. No install, live host, deployment, spreadsheet UI or digest authentication claim. The source is for David's private continuation; license not independently confirmed.
