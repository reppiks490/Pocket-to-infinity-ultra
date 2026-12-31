# Saffron S14 — original RGBA pixel grid to PNG

Encode a bounded explicit row-major #RRGGBBAA grid as an actual standard noninterlaced 8-bit RGBA PNG. Minimal IHDR/IDAT/IEND chunks, CRCs, filter 0, zlib compression. This is a lossless synthetic-asset encoder, not arbitrary image decoding, resize, manipulation, color management, or visual rendering. All transparent RGB bytes remain intact. Pixel input follows S14 #397 grid audit format. Standard library only, no external images; max dimensions 32×32 and 65,536 input bytes.

```sh
python3 grid_png.py < example-input.json > example.png
python3 -m unittest -v test_png.py
```

The binary output is a PNG file, not text; redirect as above. Example-output.json includes exact byte hex and SHA-256 for independently verifying the original synthetic 3×2 asset. Compression byte-level reproducibility verified on this Python/zlib environment; other zlib versions may encode the same pixels differently. Tests independently verify chunk lengths/CRC, format, decompressed rows and exact RGBA data, including transparent color bytes. Python3.12.16 eight CLI tests passed after initial red missing script. No browser image rendering, physical color or native Pocket claim. Invalid inputs exit2 with empty stdout.
