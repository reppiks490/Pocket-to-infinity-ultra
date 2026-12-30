"""Bounded, dependency-free PNG decoding into Pocket color grids.

All chunks are CRC-checked. Compressed scanlines are bounded before inflation.
Animation, interlacing, unsupported depths and external resources are refused.
Alpha is composited onto a supplied matte. Large images are area-sampled in
linear-light RGB to at most 2400 output pixels.
"""
import base64
import binascii
import math
import re
import struct
import zlib

from lab_core import MAX_INPUT, require, tool
from lab_files_raster import _png


_SIG = b"\x89PNG\r\n\x1a\n"
_CHANNELS = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}
_DEPTHS = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
_MAX_PIXELS = 4_194_304
_MAX_SIDE = 8192
_MAX_CHUNKS = 128
_MAX_CHUNK = 2 * 1024 * 1024


def _crc(kind, payload, value):
    require((zlib.crc32(payload, zlib.crc32(kind)) & 0xffffffff) == value,
            "PNG chunk checksum mismatch")


def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p-a), abs(p-b), abs(p-c)
    return a if pa <= pb and pa <= pc else b if pb <= pc else c


def _scanlines(data, width, height, channels, depth):
    row_bytes = (width * channels * depth + 7) // 8
    bpp = max(1, (channels * depth + 7) // 8)
    expected = height * (row_bytes + 1)
    require(expected <= 4 * _MAX_PIXELS * 4 + _MAX_SIDE,
            "Decoded image exceeds the pixel limit")
    inflater = zlib.decompressobj()
    try:
        decoded = inflater.decompress(data, expected + 1)
    except zlib.error:
        require(False, "Invalid PNG image data")
    require(len(decoded) == expected and inflater.eof and not inflater.unused_data
            and not inflater.unconsumed_tail, "PNG image data has an invalid size or trailing bytes")
    rows = []
    previous = bytearray(row_bytes)
    offset = 0
    for _ in range(height):
        method = decoded[offset]
        require(method <= 4, "Unsupported PNG row filter")
        source = decoded[offset + 1:offset + 1 + row_bytes]
        row = bytearray(row_bytes)
        if method == 0:
            row[:] = source
        else:
            for i, byte in enumerate(source):
                left = row[i-bpp] if i >= bpp else 0
                up = previous[i]
                upper_left = previous[i-bpp] if i >= bpp else 0
                if method == 1:
                    predictor = left
                elif method == 2:
                    predictor = up
                elif method == 3:
                    predictor = (left + up) // 2
                else:
                    predictor = _paeth(left, up, upper_left)
                row[i] = (byte + predictor) & 255
        rows.append(row)
        previous = row
        offset += row_bytes + 1
    return rows


def _samples(row, x, depth, channels):
    if depth < 8:
        bit = x * depth
        shift = 8 - depth - (bit & 7)
        value = (row[bit >> 3] >> shift) & ((1 << depth) - 1)
        return (value,)
    step = channels * (depth // 8)
    start = x * step
    if depth == 8:
        return tuple(row[start:start + channels])
    return tuple((row[i] << 8) | row[i + 1] for i in range(start, start + step, 2))


def _u8(value, depth):
    if depth == 8:
        return value
    if depth == 16:
        return (value + 128) // 257
    return value * 255 // ((1 << depth) - 1)


def _matte(text):
    require(type(text) is str and re.fullmatch(r"#[0-9a-fA-F]{6}", text),
            "Use a #RRGGBB matte")
    return tuple(int(text[i:i+2], 16) for i in (1, 3, 5))


@tool("raster.png_read",
      "Read a CRC-checked, non-animated, non-interlaced PNG from base64 into a color grid. "
      "Supports grayscale, RGB, indexed, grayscale-alpha and RGBA at standard bit depths. "
      "Composites transparency onto a matte. Area-downsamples large images to at most max_pixels. "
      "Metadata, animation, color profiles and external resources are not interpreted.",
      {"data": base64.b64encode(_png([[0, 1], [1, 0]], ["#000000", "#FFFFFF"], 1, -1)).decode(),
       "matte": "#FFFFFF", "max_pixels": 2400},
      {"source_width": 2, "source_height": 2, "width": 2, "height": 2,
       "downsampled": False, "colors": [["#000000", "#FFFFFF"], ["#FFFFFF", "#000000"]]})
def png_read(data: str, matte: str = "#FFFFFF", max_pixels: int = 2400) -> dict:
    require(type(data) is str and 1 <= len(data) <= MAX_INPUT
            and type(max_pixels) is int and 1 <= max_pixels <= 2400,
            "Use base64 PNG data and a pixel limit of 1–2400")
    bg = _matte(matte)
    try:
        raw = base64.b64decode(data, validate=True)
    except (ValueError, binascii.Error):
        require(False, "Use standard base64 PNG data")
    require(base64.b64encode(raw).decode("ascii") == data and len(raw) >= 45 and raw.startswith(_SIG),
            "Use canonical base64 PNG data")

    width = height = depth = color_type = None
    palette = transparency = None
    compressed = bytearray()
    chunk_count = 0
    seen_ihdr = seen_plte = seen_trns = seen_idat = idat_closed = seen_end = False
    offset = 8
    while offset < len(raw):
        require(offset + 12 <= len(raw), "Truncated PNG chunk")
        size = struct.unpack_from(">I", raw, offset)[0]
        tag = raw[offset+4:offset+8]
        end = offset + 12 + size
        require(size <= _MAX_CHUNK and end <= len(raw)
                and all(65 <= c <= 90 or 97 <= c <= 122 for c in tag)
                and (tag[2] & 32) == 0, "Invalid or unsupported PNG chunk")
        payload = raw[offset+8:offset+8+size]
        crc = struct.unpack_from(">I", raw, offset+8+size)[0]
        _crc(tag, payload, crc)
        chunk_count += 1
        require(chunk_count <= _MAX_CHUNKS and not seen_end, "Too many PNG chunks or data after IEND")
        if not seen_ihdr:
            require(tag == b"IHDR" and size == 13, "PNG must start with IHDR")
        if tag == b"IHDR":
            require(not seen_ihdr, "Duplicate PNG header")
            width, height, depth, color_type, compression, filtering, interlace = struct.unpack(">IIBBBBB", payload)
            require(1 <= width <= _MAX_SIDE and 1 <= height <= _MAX_SIDE
                    and width * height <= _MAX_PIXELS and color_type in _CHANNELS
                    and depth in _DEPTHS[color_type] and compression == filtering == interlace == 0,
                    "Unsupported PNG dimensions, encoding or interlaced image")
            seen_ihdr = True
        elif tag == b"PLTE":
            require(not seen_plte and not seen_trns and not seen_idat and 3 <= size <= 768 and size % 3 == 0
                    and color_type not in (0, 4), "Invalid or misplaced PNG palette")
            palette = [tuple(payload[i:i+3]) for i in range(0, size, 3)]
            require(color_type != 3 or len(palette) <= 1 << depth,
                    "Palette exceeds indexed bit depth")
            seen_plte = True
        elif tag == b"tRNS":
            require(not seen_trns and not seen_idat and color_type in (0, 2, 3),
                    "Invalid or misplaced PNG transparency")
            if color_type == 3:
                require(palette is not None and 1 <= size <= len(palette),
                        "Invalid palette transparency")
                transparency = list(payload)
            elif color_type == 0:
                require(size == 2, "Invalid grayscale transparency")
                transparency = struct.unpack(">H", payload)[0]
            else:
                require(size == 6, "Invalid RGB transparency")
                transparency = struct.unpack(">HHH", payload)
            seen_trns = True
        elif tag == b"IDAT":
            require(not idat_closed and (color_type != 3 or palette is not None),
                    "Invalid or misplaced PNG image data")
            seen_idat = True
            require(len(compressed) + size <= MAX_INPUT, "Compressed PNG exceeds the input limit")
            compressed.extend(payload)
        elif tag == b"IEND":
            require(size == 0 and seen_idat, "Invalid PNG end")
            seen_end = True
            offset = end
            break
        else:
            if seen_idat:
                idat_closed = True
            require(tag not in (b"acTL", b"fcTL", b"fdAT") and tag[0] & 32,
                    "Animated or unsupported critical PNG chunk")
        if tag != b"IDAT" and seen_idat:
            idat_closed = True
        offset = end
    require(seen_ihdr and seen_idat and seen_end and offset == len(raw), "Incomplete PNG image")

    channels = _CHANNELS[color_type]
    rows = _scanlines(bytes(compressed), width, height, channels, depth)
    rgba = []
    for row in rows:
        rendered = bytearray(width * 4)
        for x in range(width):
            sample = _samples(row, x, depth, channels)
            if color_type == 0:
                gray = _u8(sample[0], depth)
                color = (gray, gray, gray)
                alpha = 0 if transparency is not None and sample[0] == transparency else 255
            elif color_type == 2:
                color = tuple(_u8(v, depth) for v in sample)
                alpha = 0 if transparency is not None and sample == transparency else 255
            elif color_type == 3:
                index = sample[0]
                require(palette is not None and index < len(palette),
                        "PNG pixel refers to a missing palette entry")
                color = palette[index]
                alpha = transparency[index] if transparency is not None and index < len(transparency) else 255
            elif color_type == 4:
                gray = _u8(sample[0], depth)
                color = (gray, gray, gray)
                alpha = _u8(sample[1], depth)
            else:
                color = tuple(_u8(v, depth) for v in sample[:3])
                alpha = _u8(sample[3], depth)
            rendered[4*x:4*x+4] = bytes((*color, alpha))
        rgba.append(rendered)

    out_w, out_h = width, height
    if width * height > max_pixels:
        ratio = math.sqrt(max_pixels / (width * height))
        out_w, out_h = max(1, round(width * ratio)), max(1, round(height * ratio))
        while out_w * out_h > max_pixels:
            if out_w / width >= out_h / height:
                out_w -= 1
            else:
                out_h -= 1

    matte_linear = tuple((v / 255 / 12.92 if v / 255 <= .04045
                          else ((v / 255 + .055) / 1.055) ** 2.4) for v in bg)
    lut = tuple(i / 255 / 12.92 if i / 255 <= .04045
                else ((i / 255 + .055) / 1.055) ** 2.4 for i in range(256))

    def encode(rgb):
        values = []
        for value in rgb:
            srgb = 12.92 * value if value <= .0031308 else 1.055 * value ** (1/2.4) - .055
            values.append(min(255, max(0, round(srgb * 255))))
        return "#" + "".join(f"{v:02X}" for v in values)

    pixels = []
    for oy in range(out_h):
        y0, y1 = oy * height / out_h, (oy + 1) * height / out_h
        output_row = []
        for ox in range(out_w):
            x0, x1 = ox * width / out_w, (ox + 1) * width / out_w
            sums = [0.0, 0.0, 0.0]
            area = 0.0
            for sy in range(math.floor(y0), math.ceil(y1)):
                wy = min(y1, sy + 1) - max(y0, sy)
                row = rgba[sy]
                for sx in range(math.floor(x0), math.ceil(x1)):
                    weight = wy * (min(x1, sx + 1) - max(x0, sx))
                    alpha = row[4*sx+3] / 255
                    for channel in range(3):
                        value = lut[row[4*sx+channel]] * alpha + matte_linear[channel] * (1-alpha)
                        sums[channel] += weight * value
                    area += weight
            output_row.append(encode(tuple(v / area for v in sums)))
        pixels.append(output_row)
    return {"source_width": width, "source_height": height, "width": out_w, "height": out_h,
            "downsampled": (out_w, out_h) != (width, height),
            "matte": "#" + "".join(f"{v:02X}" for v in bg), "colors": pixels}

