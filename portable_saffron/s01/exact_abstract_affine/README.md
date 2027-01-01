# Exact abstract 2-D affine transformation

Use a supplied rational 2-by-3 matrix and up to 64 points. First two entries per row are linear coefficients; third is translation. Exact outputs, determinant, orientation and inverse when non-singular. No physical coordinate, geographic, sensor, navigation, or real-world inference. Singular transforms are valid but have no inverse. Python 3 standard library only.

Run: python3 -B affine.py <example.json
Test: python3 -B -m unittest -v
