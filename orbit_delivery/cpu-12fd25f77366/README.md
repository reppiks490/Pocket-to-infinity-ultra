# Optional SmolLM2 data for Pocket

This is one 271,182,499-byte, standard ZIP of four unmodified files and their notices. No download manager, account or cloud API is needed. This model is optional. The normal Pocket guide never loads these data.

Get all nine files named `Pocket-CPU-12fd25f77366.zip.part001` through `.part009` and `MANIFEST.json` into one folder. A checkout of this directory already contains them. Retain the license and the attribution in `README.txt`. See [the input pins](../../orbit_cpu/assets.py), [Apache License 2.0](LICENSE-Apache-2.0.txt) and [per-part hashes](SHA256SUMS).

## Offline assembly

From a trusted copy of the same Pocket source, choose a new absolute output folder **outside the checkout** and run

```sh
python3 -IBS scripts/cpu_bundle.py join orbit_delivery/cpu-12fd25f77366 /absolute/new-folder --extract
python3 -IBS scripts/fetch_cpu_data.py /absolute/new-folder/model
```

For separately downloaded parts, give their folder as the first path. The verifier checks part names, lengths, digests, total size, whole archive digest, member names and the four fixed payloads. It never installs software or replaces a file. To rebuild the package and test refusal of damaged copies run `python3 -IBS tests/check_cpu_distribution.py orbit_delivery/cpu-12fd25f77366`.

For a raw rebuild without the wrapper, concatenate the nine binary parts in strict numeric order. Check the ZIP SHA-256 against `ae9ab5c31c66aeceffd226b68e72608237405f84dacf8a5d51f6289bd5c0e6f8` before extraction. Keep the data separate from your source. The publisher's original inputs can also be retrieved explicitly by revision with the verifier's `--fetch` option.
