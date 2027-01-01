# Typed abstract rectangle coverage CSV
Pinned #872 sparse receipt and #870 measure. UTF8 quoted CRLF, 4 coordinates per declared ID, literal json raw prefix and exact typed state; valid subset rectangle/depth/summary explicitly scoped, separate bounding box, no inferred missing coordinates. Max210 data rows x12 columns. Python standard library: python3 -B rect_csv.py <example.json >result.csv; python3 -B -m unittest -v. Four methods/oversize refusal,32 rectangle max, Unicode/quotes/CRLF, null and invalid extent, complete overlap. No spreadsheet evaluation or physical dimension/mapping claim. S09/S12 consume, integration review.
2d11e4a6c7a294bb99eadfebe23ea580a5638bf3a56a9be51da14a3887b0a581  rect_csv.py
eb24e2238f12c1a8a90f75de4d2103f318b2e965b0ff46ea9b831faf419f4f7e  rect_sparse.py
6677e76ccef3f1ea21b66d8e0161a3882619da8dc35e153b0390c5aeec9e8f73  rectangle_coverage.py
0cd4295b1dad7f264a234165c6d34ca57a422cbc14199190026bbf10411d6eea  test_csv.py
1bf5e1b7d12d1da756f16f47ccd4404829cf3308bd905b76982c3d83f366f0b2  example.csv
1f64cb5c6959b2563608ca1446fb78f87cc7a46d07568588a1dc1e0dd49b2a5e  example.json
