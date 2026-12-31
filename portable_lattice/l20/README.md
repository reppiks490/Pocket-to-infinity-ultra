# Lattice L20 · Complete offline source acceptance pack

A fixed integrated source bundle of L01–L19 and E01; no package registry, installer, dynamic operation dispatch, arbitrary input execution or provider/network access. This package deliberately omits nested ZIP copies, preserving original checked member bytes. Original ZIP SHA-256s are recorded, not substitutes for the originals. Original member SHA256SUMS remain in each module. E01 root MANIFEST.json is preserved and its four sibling imports are exact reviewed source bytes shared with L01/L02/L04/L16.

## Verify from a clean extraction of the SHA-256-verified release ZIP

```sh
python3 -I -B portable_lattice/l20/verify.py
```

The fixed verifier first validates every pinned source and fixture against the source manifest whose digest is compiled into the verifier, and refuses missing, unknown, nonregular or symlinked paths; it then runs the 19 explicit component unittest modules and E01 suite, the L20 verifier tests, and exact byte comparisons for each original CLI fixture (two for L14, one for every other mission and E01). L20 itself does not invoke input-selected code or commands; it runs a literal list of original reviewed synthetic unit tests and CLIs with fixed paths. Use the supplied release SHA-256 through a trusted channel before executing this verifier: a modified verifier is not a trust root. The source manifest/verification receipt are not cryptographic signatures. Additional files or caches created after extraction cause refusal; use a new extraction. L20 receipt is not a source input and is excluded from the source manifest to avoid recursive digest dependencies. No native installation or arbitrary runtime execution inferred.

The output reports actual observed method counts per suite and fixture passes. No aggregate acceptance beyond these exact synthetic inputs, no hosted CI or live data claims, no statistical/model capability claim. Base 69ca61a43e267439fd10e0c803a3908a2ca6eb5f, claim 8243776391.
