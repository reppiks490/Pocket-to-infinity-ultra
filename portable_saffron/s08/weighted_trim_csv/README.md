# Exact typed weighted-trim CSV

A fixed companion for Saffron #479. Run `python3 -B trim_csv.py < example.json > result.csv`. It invokes only the exact pinned local weighted_trim.py dependency, checks the SHA-256 before import, and reconstructs the entire typed **result receipt** in memory before releasing CSV. It does not reconstruct the original observation rows: duplicates and zero weights are aggregated by the worksheet. Keep the original input JSON for audit.

Columns: kind,key,value,weight,retained_weight. Fields use i: (integer), s: (string), r: (exact rational string). Text prefixes preserve negative and fractional fields as inert text instead of requesting spreadsheet formula interpretation or silent numeric conversion. The original source digest remains in the field rows. No spreadsheet execution or import behavior is certified. Limits match source input 65536 bytes and output 262144 bytes. Dependency mismatch and malformed input refuse without output.

Run `python3 -B -m unittest -v test_trim_csv`. The tests independently reconstruct the full receipt for signed fractional, 64-row and zero-weight cases; example exact twice; malformed input and altered dependency refused. The example-header test failed on an inert stub before code. This is new standalone source only, not a registered Pocket tool.

Dependency source from #479 head 02f23f7e109950669111fbde9fbd56d924f94438, SHA b643b322ec9776f8dd20feb77873abca99253262e3501b3c2fb0e8d6932ae558.
