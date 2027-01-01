# Saffron capped allocation toolkit
Original reviewed synthetic ordinary allocation. Reserve minimums, distribute remaining units by weight while respecting capacity, allocate whole units by largest remainder. Compare delivered values without assuming unobserved values are zero. The result is not an actual inventory record or financial advice.

Start with example.html, example.csv and example-workbooks.zip (literal worksheets); plan-example.json and example.json are editable synthetic inputs. Run Python 3.12 or Node 24 already installed:
- python3 -B -m unittest -v
- python3 -B capped_allocate.py < plan-example.json
- python3 -B allocation_observation.py < example.json
- python3 -B allocation_csv.py < example.json > allocation.csv
- python3 -B allocation_xlsx.py < example.json > workbooks.zip
- python3 -B render_allocation.py < example.json > report.html
- python3 -B oracle.py; python3 -B verify_grid.py; python3 -B verify_bars.py; python3 -B inspect_layout.py; python3 -B compare.py

Workbook's scoped literal derivative permits up to 4096 UTF-16 units/cell and 250000/grid, not every valid CSV. Unsupported cases explicitly refuse rather than truncate. Node counterpart supports parsed safe-integer allocation only, not raw lexical parser parity. Actual Office, browser, phone and installed Pocket not tested. SHA identifies content, not authenticity. SOURCE_PINS.json identifies exact original reviewed files; no third-party dependency or private archive included.
