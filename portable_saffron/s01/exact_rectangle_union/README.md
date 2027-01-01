# Exact abstract rectangle union
Original bounded 1–32 positive half-open axis-aligned rectangles, unique ASCII IDs, exact rational coordinates, grid of endpoint partitions. Exact union, overlap (covered depth >=2), summed area, bounding box and uncovered box area, every exact multiplicity area; touching edges do not overlap. Float collision diagnostic and conservation. Abstract coordinate layout only, no mapping, physical engineering or safety-critical claim. Python standard library: python3 -B rectangle_coverage.py <example.json; python3 -B -m unittest -v. Five methods/5 refusals; offset1e18, overlap/touch, 32 coincident rectangles. Red missing module, deterministic replay. S02 exact display/S03 sparse/S05 oracle.
6677e76ccef3f1ea21b66d8e0161a3882619da8dc35e153b0390c5aeec9e8f73  rectangle_coverage.py
2fa059e172c6228fbaf65017fe0175219d481c4559d97b12718ba8e50b37673b  test_rect.py
651821b1f2cdf0b0e756d0b1a6b54f4269ecb01e8a6b0d3a3b7d2c0feefaa4db  example.expected.json
5ec9b2439799dec6fa86605b9b2331f3b9cb376246eaa6d02fc718cb6ad22bbf  example.json
