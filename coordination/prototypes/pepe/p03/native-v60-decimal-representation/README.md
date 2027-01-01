# P03: v60 independent exact decimal representability benchmark

Pin exact native source commit 52dd080c5a6c498b8d2a6de2ea930e4273faa302; validate native kit SHA256SUMS first. Run `python -I -B benchmark.py /path/to/native_data.py`. Six distinct 128-value workloads, independent divisibility/Decimal oracle. 12 fresh-process successes and 12 expected refusals, 15,408 field assertions, identical results across transports. No inferred precision, consequential decisions, external host activation or deployment. Evidence only.
