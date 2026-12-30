"""Bounded raster processing on row-major pixel arrays. Black = 0, white = 255."""
import collections
import math
import re
import struct
import zlib

from lab_core import artifact, require, tool
from lab_files_color import _rgb


_GRAY = [[0, 0, 0], [0, 255, 0], [0, 0, 0]]
_TILE = {'pixels': [[0, 1], [1, 0]], 'palette': ['#3163C0', '#FFEFAA']}


def _check(pixels):
    require(pixels and pixels[0], 'Supply a rectangular pixel matrix')
    w, h = len(pixels[0]), len(pixels)
    require(w*h <= 4096 and all(len(row) == w and min(row) >= 0 and max(row) <= 255 for row in pixels),
            'Use a rectangular array with 1–4096 pixels in 0–255')
    return w, h


def _grid(pixels, **meta):
    return {'pixels': pixels, 'width': len(pixels[0]), 'height': len(pixels), **meta}


def _byte(x):
    return min(255, max(0, round(x)))


def _png(pixels, palette, scale, transparent):
    w, h = _check(pixels)
    require(1 <= scale <= 128 and w*scale <= 1024 and h*scale <= 1024 and w*h*scale**2 <= 262144,
            'Limit output to 1024 per side and 262144 pixels')
    require(1 <= len(palette) <= 256 and max(map(max, pixels)) < len(palette), 'Pixel indices must match palette')
    require(-1 <= transparent < len(palette), 'Use -1 or a palette index for transparency')
    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag+data))
    body = b''.join((b'\x00' + b''.join(bytes([x])*scale for x in row))*scale for row in pixels)
    out = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>2I5B', w*scale, h*scale, 8, 3, 0, 0, 0))
    out += chunk(b'PLTE', b''.join(bytes(_rgb(c)) for c in palette))
    if transparent >= 0:
        out += chunk(b'tRNS', b'\xff' * transparent + b'\x00')
    return out + chunk(b'IDAT', zlib.compress(body, 9)) + chunk(b'IEND', b'')


@tool('raster.png', 'Render palette-indexed pixel art as a scaled PNG with optional transparent index.',
      {**_TILE, 'scale': 10}, {'width': 20, 'height': 20, 'colors': 2})
def png(pixels: list[list[int]], palette: list[str], scale: int = 1, transparent: int = -1) -> dict:
    data = _png(pixels, palette, scale, transparent)
    return artifact('pixel.png', 'image/png', data, width=len(pixels[0])*scale, height=len(pixels)*scale,
                    colors=len(set(x for row in pixels for x in row)))


@tool('raster.ico', 'Generate a Windows ICO favicon with multiple embedded PNG sizes from square palette-indexed pixel art.',
      {**_TILE, 'sizes': [16, 32]}, {'sizes': [16, 32], 'images': 2})
def ico(pixels: list[list[int]], palette: list[str], sizes: list[int], transparent: int = -1) -> dict:
    w, h = _check(pixels)
    require(w == h and sizes and len(sizes) == len(set(sizes)) <= 8 and all(
        8 <= s <= 256 and s % w == 0 and s//w <= 128 for s in sizes), 'Use distinct sizes 8–256 divisible by the square side')
    entries, data = bytearray(struct.pack('<HHH', 0, 1, len(sizes))), bytearray()
    for s in sizes:
        payload = _png(pixels, palette, s//w, transparent)
        entries.extend(struct.pack('<BBBBHHII', s%256, s%256, len(palette)%256, 0, 1, 8, len(payload),
                                   6 + 16*len(sizes) + len(data)))
        data.extend(payload)
    return artifact('favicon.ico', 'image/vnd.microsoft.icon', entries + data, images=len(sizes), sizes=sizes)


@tool('raster.bmp', 'Encode a matrix of hex RGB colors into an uncompressed 24-bit BMP with padded scanlines.',
      {'colors': [['#000000', '#FFFFFF'], ['#FF0000', '#00FF00']]}, {'bytes': 70, 'stride': 8})
def bmp(colors: list[list[str]]) -> dict:
    require(colors and colors[0] and all(len(row) == len(colors[0]) for row in colors), 'Use a rectangular color image')
    w, h = len(colors[0]), len(colors)
    stride = ((w*3 + 3)//4)*4
    data = struct.pack('<2sI4xI', b'BM', 54 + stride*h, 54)
    data += struct.pack('<IiiHHIIiiII', 40, w, h, 1, 24, 0, stride*h, 2835, 2835, 0, 0)
    data += b''.join(b''.join(bytes(reversed(_rgb(c))) for c in row).ljust(stride, b'\0') for row in reversed(colors))
    return artifact('image.bmp', 'image/bmp', data, width=w, height=h, stride=stride)


@tool('raster.pgm_read', 'Read plain P2 Netpbm graymaps with comments and normalize sample depth to 8-bit pixels.',
      {'text': 'P2\n# tile\n2 2\n3\n0 1\n2 3'}, {'pixels': [[0, 85], [170, 255]]})
def pgm_read(text: str) -> dict:
    fields = re.sub(r'#[^\n\r]*', '', text).split()
    require(len(fields) > 4 and fields[0] == 'P2' and all(re.fullmatch('[0-9]{1,5}', s) for s in fields[1:]),
            'Use an ASCII P2 graymap')
    w, h, peak, *data = map(int, fields[1:])
    require(1 <= w <= 512 and 1 <= h <= 512 and w*h == len(data) <= 4096 and 1 <= peak <= 65535
            and max(data) <= peak, 'Check dimensions, sample depth and values')
    return _grid([[round(x*255/peak) for x in data[i:i+w]] for i in range(0, len(data), w)], originalMax=peak)


@tool('raster.resize', 'Resample a grayscale matrix using bilinear interpolation at aligned pixel centers.',
      {'pixels': [[0, 100], [100, 200]], 'width': 3, 'height': 3},
      {'pixels': [[0, 50, 100], [50, 100, 150], [100, 150, 200]]})
def resize(pixels: list[list[int]], width: int, height: int) -> dict:
    w, h = _check(pixels)
    require(1 <= width <= 512 and 1 <= height <= 512 and width*height <= 4096, 'Use at most 4096 output pixels')
    def sample(x, y):
        u, v = max(0, (x+.5)*w/width-.5), max(0, (y+.5)*h/height-.5)
        i, j = int(u), int(v)
        def line(row):
            return row[i] + (u-i)*(row[min(w-1, i+1)]-row[i])
        a, b = line(pixels[j]), line(pixels[min(h-1, j+1)])
        return _byte(a + (v-j)*(b-a))
    return _grid([[sample(x, y) for x in range(width)] for y in range(height)])


@tool('raster.autocrop', 'Trim matching grayscale borders to a foreground bounding box with tolerance and padding.',
      {'pixels': _GRAY}, {'pixels': [[255]], 'left': 1, 'top': 1})
def autocrop(pixels: list[list[int]], background: int = 0, tolerance: int = 0, padding: int = 0) -> dict:
    w, h = _check(pixels)
    require(0 <= background <= 255 and 0 <= tolerance <= 255 and padding >= 0, 'Invalid border settings')
    points = [(x, y) for y, row in enumerate(pixels) for x, c in enumerate(row) if abs(c-background) > tolerance]
    require(points, 'No foreground pixels')
    xs, ys = zip(*points)
    left, top = max(0, min(xs)-padding), max(0, min(ys)-padding)
    return _grid([r[left:max(xs)+padding+1] for r in pixels[top:max(ys)+padding+1]], left=left, top=top)


def _windows(pixels, radius, fn):
    w, h = _check(pixels)
    require(1 <= radius <= 4, 'Use radius 1–4')
    def apply(x, y):
        return fn([pixels[max(0, min(h-1, j))][max(0, min(w-1, i))]
                   for j in range(y-radius, y+radius+1) for i in range(x-radius, x+radius+1)])
    return [[apply(x, y) for x in range(w)] for y in range(h)]


@tool('raster.kernel', 'Apply an odd square correlation kernel to grayscale pixels with replicated borders and optional bias.',
      {'pixels': _GRAY, 'kernel': [[0, 0, 0], [0, .5, 0], [0, 0, 0]]},
      {'pixels': [[0, 0, 0], [0, 128, 0], [0, 0, 0]]})
def kernel(pixels: list[list[int]], kernel: list[list[float]], bias: float = 0) -> dict:
    require(len(kernel) in (3, 5, 7, 9) and all(len(row) == len(kernel) for row in kernel), 'Use a 3, 5, 7 or 9 square')
    weights = [c for row in kernel for c in row]
    return _grid(_windows(pixels, len(kernel)//2, lambda p: _byte(bias + sum(a*b for a,b in zip(p, weights)))))


@tool('raster.median', 'Remove impulse noise with a grayscale median filter and replicated borders.',
      {'pixels': _GRAY}, {'pixels': [[0, 0, 0], [0, 0, 0], [0, 0, 0]]})
def median(pixels: list[list[int]], radius: int = 1) -> dict:
    return _grid(_windows(pixels, radius, lambda p: sorted(p)[len(p)//2]))


@tool('raster.sobel', 'Detect grayscale edges via Sobel gradient magnitude scaled by one quarter and clipped.',
      {'pixels': [[0, 0, 255]]}, {'pixels': [[0, 255, 255]]})
def sobel(pixels: list[list[int]]) -> dict:
    def magnitude(p):
        dx = p[2]+2*p[5]+p[8] - p[0]-2*p[3]-p[6]
        dy = p[6]+2*p[7]+p[8] - p[0]-2*p[1]-p[2]
        return _byte(math.hypot(dx, dy)/4)
    return _grid(_windows(pixels, 1, magnitude))


@tool('raster.morphology', 'Erode, dilate, open or close grayscale shapes using a square structuring element.',
      {'pixels': _GRAY, 'method': 'dilate'}, {'pixels': [[255]*3 for _ in range(3)]})
def morphology(pixels: list[list[int]], method: str, radius: int = 1) -> dict:
    ops = {'erode': [min], 'dilate': [max], 'open': [min, max], 'close': [max, min]}
    require(method in ops, 'Choose erode, dilate, open or close')
    for fn in ops[method]:
        pixels = _windows(pixels, radius, fn)
    return _grid(pixels)


def _hist(pixels):
    _check(pixels)
    counts = [0]*256
    for row in pixels:
        for x in row:
            counts[x] += 1
    return counts


@tool('raster.equalize', 'Equalize grayscale contrast with the normalized cumulative histogram, preserving uniform images.',
      {'pixels': [[50, 50, 80, 90]]}, {'pixels': [[0, 0, 128, 255]]})
def equalize(pixels: list[list[int]]) -> dict:
    hist = _hist(pixels)
    first = next(n for n in hist if n)
    total, count, lut = sum(hist), 0, []
    for i, n in enumerate(hist):
        count += n
        lut.append(round((count-first)*255/(total-first)) if total > first else i)
    return _grid([[lut[x] for x in row] for row in pixels], levels=sum(bool(x) for x in hist))


@tool('raster.otsu', 'Segment a grayscale image by the earliest Otsu threshold maximizing between-class variance.',
      {'pixels': [[5, 7, 180, 190]]}, {'threshold': 7, 'pixels': [[0, 0, 255, 255]]})
def otsu(pixels: list[list[int]]) -> dict:
    hist = _hist(pixels)
    n, total = sum(hist), sum(i*x for i, x in enumerate(hist))
    left = weight = 0
    best, threshold = -1, None
    for i, k in enumerate(hist):
        left += k
        weight += k*i
        if 0 < left < n:
            score = (weight*n-total*left)**2 / (left*(n-left))
            if score > best:
                best, threshold = score, i
    require(threshold is not None, 'Use two or more gray levels')
    return _grid([[255 if x > threshold else 0 for x in row] for row in pixels], threshold=threshold)


@tool('raster.dither', 'Convert a grayscale image to black and white with Floyd–Steinberg error diffusion.',
      {'pixels': [[128, 128, 128, 128]]}, {'pixels': [[255, 0, 255, 0]]})
def dither(pixels: list[list[int]]) -> dict:
    w, h = _check(pixels)
    out = [r[:] for r in pixels]
    for y in range(h):
        for x in range(w):
            value = out[y][x]
            out[y][x] = 255 if value >= 127.5 else 0
            err = (value - out[y][x])/16
            for dx, dy, factor in [(1,0,7), (-1,1,3), (0,1,5), (1,1,1)]:
                if 0 <= x+dx < w and y+dy < h:
                    out[y+dy][x+dx] += factor*err
    return _grid(out)


def _neighbors(x, y, w, h):
    for i, j in [(x-1,y), (x+1,y), (x,y-1), (x,y+1)]:
        if 0 <= i < w and 0 <= j < h:
            yield i, j


@tool('raster.fill', 'Flood fill the four-connected region within a grayscale tolerance of the seed pixel.',
      {'pixels': _GRAY, 'x': 0, 'y': 0, 'value': 64}, {'filled': 8})
def fill(pixels: list[list[int]], x: int, y: int, value: int, tolerance: int = 0) -> dict:
    w, h = _check(pixels)
    require(0 <= x < w and 0 <= y < h and 0 <= value <= 255 and 0 <= tolerance <= 255, 'Check seed and color')
    seed = pixels[y][x]
    seen, stack = {(x,y)}, [(x,y)]
    out = [r[:] for r in pixels]
    while stack:
        i, j = stack.pop()
        out[j][i] = value
        for u, v in _neighbors(i, j, w, h):
            if (u,v) not in seen and abs(pixels[v][u]-seed) <= tolerance:
                seen.add((u,v))
                stack.append((u,v))
    return _grid(out, filled=len(seen))


@tool('raster.components', 'Label four-connected foreground islands above a threshold and measure their pixel areas.',
      {'pixels': [[255, 0, 0], [0, 255, 255]]}, {'count': 2, 'areas': [1, 2]})
def components(pixels: list[list[int]], threshold: int = 0) -> dict:
    w, h = _check(pixels)
    require(0 <= threshold < 255, 'Use threshold 0–254')
    labels, areas = [[0]*w for _ in pixels], []
    for y, row in enumerate(pixels):
        for x, c in enumerate(row):
            if c <= threshold or labels[y][x]:
                continue
            areas.append(0)
            labels[y][x] = len(areas)
            stack = [(x,y)]
            while stack:
                areas[-1] += 1
                for i, j in _neighbors(*stack.pop(), w, h):
                    if pixels[j][i] > threshold and not labels[j][i]:
                        labels[j][i] = len(areas)
                        stack.append((i,j))
    return {'labels': labels, 'areas': areas, 'count': len(areas)}


@tool('raster.distance', 'Compute a Manhattan distance transform to the nearest zero-valued background pixel.',
      {'pixels': [[0, 255, 255], [255, 255, 255]]}, {'distances': [[0, 1, 2], [1, 2, 3]], 'max': 3})
def distance(pixels: list[list[int]]) -> dict:
    w, h = _check(pixels)
    dist = [[-1 if c else 0 for c in row] for row in pixels]
    queue = collections.deque((x, y) for y, row in enumerate(dist) for x, v in enumerate(row) if v == 0)
    require(queue, 'Supply at least one background zero')
    while queue:
        x, y = queue.popleft()
        for i, j in _neighbors(x, y, w, h):
            if dist[j][i] < 0:
                dist[j][i] = dist[y][x] + 1
                queue.append((i, j))
    return {'distances': dist, 'max': max(map(max, dist))}


@tool('raster.seam', 'Identify and remove a minimum-energy vertical seam for content-aware grayscale image resizing.',
      {'pixels': [[0, 0, 255], [0, 0, 255]]}, {'seam': [0, 0], 'width': 2})
def seam(pixels: list[list[int]]) -> dict:
    w, h = _check(pixels)
    require(w >= 2, 'At least two columns are required')
    cost = _windows(pixels, 1, lambda p: abs(p[3]-p[5]) + abs(p[1]-p[7]))
    back = []
    for y in range(1, h):
        choices = [min(range(max(x-1, 0), min(x+2, w)), key=cost[y-1].__getitem__) for x in range(w)]
        cost[y] = [v + cost[y-1][i] for v, i in zip(cost[y], choices)]
        back.append(choices)
    path = [cost[-1].index(min(cost[-1]))]
    for row in reversed(back):
        path.append(row[path[-1]])
    path.reverse()
    return _grid([row[:i] + row[i+1:] for row, i in zip(pixels, path)], seam=path, energy=min(cost[-1]))


@tool('raster.compare', 'Measure grayscale image error with absolute difference map, RMSE and peak signal-to-noise ratio.',
      {'a': [[0, 0]], 'b': [[0, 2]]}, {'absolute': [[0, 2]], 'mse': 2})
def compare(a: list[list[int]], b: list[list[int]]) -> dict:
    require(_check(a) == _check(b), 'Use two equal-sized matrices')
    diff = [[abs(x-y) for x, y in zip(r, s)] for r, s in zip(a, b)]
    mse = sum(x*x for row in diff for x in row) / (len(a)*len(a[0]))
    return {'absolute': diff, 'mse': mse, 'rmse': math.sqrt(mse), 'identical': not mse,
            'psnrDb': 10*math.log10(255**2/mse) if mse else None}
