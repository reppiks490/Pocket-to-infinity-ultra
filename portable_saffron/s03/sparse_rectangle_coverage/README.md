# Sparse abstract rectangle coverage
Pinned #870. Each declared unique rectangle ID has four typed coordinate states; absent/null/blank/invalid/observed zero distinct. Invalid ordered extent is separate from incomplete coordinates. Known valid rectangles have their own exact coverage/bounding box; full result remains null unless all declared rectangles valid. No missing geometry invented, no physical unit/mapping claim. Python standard library: python3 -B rect_sparse.py <example.json; python3 -B -m unittest -v. Four methods/3 schema refusals,32 max, invalid extent/zero/Unicode, exact replay and6 readbacks. S05/S08 consume.
eb24e2238f12c1a8a90f75de4d2103f318b2e965b0ff46ea9b831faf419f4f7e  rect_sparse.py
6677e76ccef3f1ea21b66d8e0161a3882619da8dc35e153b0390c5aeec9e8f73  rectangle_coverage.py
5507b785f6a92c01a163711ad206dc1b4f3dad74deb276b61a8d3402d3c73641  test_coverage.py
f9168a344015661991d120bde5af6a674ff73c06475eb55ac87b69af3b4a1151  example.expected.json
1f64cb5c6959b2563608ca1446fb78f87cc7a46d07568588a1dc1e0dd49b2a5e  example.json
