# Exact aligned category-count comparison
Original descriptive comparison of 1–128 explicitly declared ASCII categories, two complete nonnegative integer count tables and positive totals. Exact raw mass overlap/union/Jaccard and normalized share differences/total variation/overlap. Equal shares can coexist with unequal raw counts. Float collision warning; no missing category assumed zero, no prediction or personal classification. Python standard library: python3 -B histogram_compare.py <example.json; python3 -B -m unittest -v. Five tests/five refusals, disjoint and proportional examples, high-magnitude nonzero share difference, max128 labels. Red missing module; exact replay. S02 display/S03 sparse/S05 independent controls.
e817bde2c76c66db2fb5ba19a75e706ddcccbe92f2d0ae731886e3be338a2d02  histogram_compare.py
fcb0234ae934808c17babaeed78c79895053b7161e5658f4d2ff82cbdba0e92d  test_histogram.py
34be013fa402be1dbaaaba5f5c08c3f5dd64543dcc130fde0c250a9aa9100bf6  example.expected.json
dfdf2586a8366d8309f51855c752bda1c4889602cf926f7f8a5603dd767462a1  example.json
