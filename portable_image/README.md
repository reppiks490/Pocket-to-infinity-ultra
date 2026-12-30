# Small native PNG transformations

Six fixed first-party pixel operations using the already installed Pillow
13.0.0 and the original pinned portable_raster/native_pixels.py read contract.
Caller provides bounded PNG base64 only. This is a software library for
ordinary synthetic images and data visualization, not a model or a browser.

- image.png_crop: exact half-open rectangle inside source.
- image.png_resize_nearest: explicit nearest-neighbor to bounded dimensions.
- image.png_pad: paste exact source pixels on an RGBA canvas at explicit
  nonclipping position (no alpha blending).
- image.png_alpha_composite: equal-size RGBA source-over overlay.
- image.png_contact_sheet: center 2–6 unscaled supplied tiles inside a fixed
  regular grid; exact placement metadata.
- image.png_palette_histogram: exact RGBA occupancy, including transparent
  pixels and hidden RGB; descending count and RGBA tie order, omitted count.

The original limits remain: 100,000 base64 characters per source, 512x512,
8-bit, PNG only, one frame, bounded chunk framing and no compressed metadata.
Outputs must fit the same input limits; output is rebuilt solely from decoded
RGBA data, no caller metadata. Each operation returns hashes of source/result
and decoded pixels. Aggregate JSON input <=240,000 bytes. No file paths,
downloads, external images, medical/identity inference or perceptual claims.

    python -I -B portable_image/native_image.py list
    python -I -B portable_image/verify_image.py
    python -I -B portable_image/verify_image.py --unified
    python -I -B portable_image/verify_image_transport.py

Known synthetic color tiles pass exact independent pixel and PNG reads,
including the combined contact sheet audited by existing verified tools.
