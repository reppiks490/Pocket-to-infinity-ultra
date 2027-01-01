"""Offline raster workbench for rectangular grayscale, mask and RGB pixel grids."""
from collections import deque
import math
import re

from pocket_executor import Refused


def require(ok, reason):
    if not ok:
        raise Refused(reason)


def integer(lo, hi):
    return {"type": "integer", "minimum": lo, "maximum": hi}


def array(item, lo, hi):
    return {"type": "array", "items": item, "minItems": lo, "maxItems": hi}


BYTE = integer(0, 255)
SIZE = integer(1, 48)
INDEX = integer(0, 47)
OFFSET = integer(-47, 47)
IMAGE = array(array(BYTE, 1, 48), 1, 48)
MASK = array(array(integer(0, 1), 1, 48), 1, 48)
KERNEL = array(array(integer(-32, 32), 3, 3), 3, 3)
RGB = array(BYTE, 3, 3)
RUNS = array(array(integer(0, 2304), 2, 2), 1, 2304)
SPECS = {}


def operation(name, image=IMAGE, **extra):
    def register(fn):
        props = {"image": image, **extra} if image is not None else extra
        SPECS["raster." + name] = (fn, props)
        return fn
    return register


def input_schema(route):
    props = SPECS[route][1]
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def validate(v, spec):
    kind = spec["type"]
    if kind == "integer":
        # Treat integral JSON numbers alike in Python and JavaScript.
        require(type(v) in (int, float) and spec["minimum"] <= v <= spec["maximum"]
                and int(v) == v, "Expected bounded integer")
        return int(v)
    if kind == "string":
        require(isinstance(v, str) and len(v) <= spec["maxLength"], "Text exceeds its bound")
        return v
    if kind == "array":
        require(isinstance(v, list) and spec["minItems"] <= len(v) <= spec["maxItems"], "Invalid array length")
        return [validate(item, spec["items"]) for item in v]
    raise Refused("Unsupported raster argument type")


def checked_args(route, args):
    require(route in SPECS, "Unknown raster operation")
    fn, props = SPECS[route]
    require(isinstance(args, dict) and set(args) == set(props), "Unexpected raster fields")
    values = {k: validate(args[k], s) for k, s in props.items()}
    for k in ("image", "other", "mask", "template", "rgb", "indices"):
        if k in values:
            rows = values[k]
            require(all(len(row) == len(rows[0]) for row in rows), "Raster must be rectangular")
    return values

def compute(route,args):
    values=checked_args(route,args)
    return SPECS[route][0](**values)


def render(w, h, fn):
    return [[fn(x, y) for x in range(w)] for y in range(h)]


def clip(byte):
    return min(255, max(0, math.floor(byte + 0.5)))


def near(image, x, y):
    return image[min(len(image)-1, max(0, y))][min(len(image[0])-1, max(0, x))]


def inside(image, x, y):
    return 0 <= x < len(image[0]) and 0 <= y < len(image)


def aligned(a, b):
    require(len(a) == len(b) and len(a[0]) == len(b[0]), "Image dimensions differ")


def remap(image, fn):
    return {"image": [[fn(v) for v in row] for row in image]}


@operation("crop", x=INDEX, y=INDEX, width=SIZE, height=SIZE)
def crop(image, x, y, width, height):
    require(inside(image, x+width-1, y+height-1), "Crop exceeds raster")
    return {"image": [row[x:x+width] for row in image[y:y+height]]}


@operation("orient", exif=integer(1, 8))
def orient(image, exif):
    rows = [r[:] for r in image]
    if exif >= 5:
        rows = [list(row) for row in zip(*rows)]
    if exif in (2, 3, 6, 7):
        rows = [r[::-1] for r in rows]
    if exif in (3, 4, 7, 8):
        rows.reverse()
    return {"image": rows}


@operation("resize_bilinear", width=SIZE, height=SIZE)
def resize(image, width, height):
    def at(x, y):
        u = (x+0.5)*len(image[0])/width - 0.5
        v = (y+0.5)*len(image)/height - 0.5
        i, j = math.floor(u), math.floor(v)
        f, g = u-i, v-j
        return clip((1-g)*((1-f)*near(image,i,j)+f*near(image,i+1,j))
                    +g*((1-f)*near(image,i,j+1)+f*near(image,i+1,j+1)))
    return {"image": render(width, height, at)}


@operation("pad", left=INDEX, top=INDEX, right=INDEX, bottom=INDEX, value=BYTE)
def pad(image, left, top, right, bottom, value):
    w, h = len(image[0])+left+right, len(image)+top+bottom
    require(w <= 48 and h <= 48, "Padded image exceeds bound")
    return {"image": render(w, h, lambda x,y: image[y-top][x-left] if inside(image,x-left,y-top) else value)}


@operation("tile", width=SIZE, height=SIZE)
def tile(image, width, height):
    return {"image": render(width,height,lambda x,y: image[y % len(image)][x % len(image[0])])}


@operation("composite", other=IMAGE, mask=IMAGE)
def composite(image, other, mask):
    aligned(image, other)
    aligned(image, mask)
    return {"image": render(len(image[0]),len(image),lambda x,y:
                             clip((image[y][x]*(255-mask[y][x])+other[y][x]*mask[y][x])/255))}


@operation("absolute_difference", other=IMAGE)
def difference(image, other):
    aligned(image, other)
    grid = render(len(image[0]),len(image),lambda x,y: abs(image[y][x]-other[y][x]))
    return {"image": grid, "sum_absolute_error":sum(map(sum,grid)),
            "changed_pixels":sum(v != 0 for row in grid for v in row)}


@operation("threshold", cutoff=BYTE)
def threshold(image, cutoff):
    return remap(image, lambda v: int(v >= cutoff))


def histogram(image):
    bins = [0]*256
    for row in image:
        for v in row:
            bins[v] += 1
    return bins


@operation("otsu")
def otsu(image):
    bins = histogram(image)
    total = sum(bins)
    amount = sum(i*n for i,n in enumerate(bins))
    count, part, best, pivot = 0, 0, -1, next(i for i,n in enumerate(bins) if n)
    for i in range(255):
        count += bins[i]
        part += bins[i]*i
        if 0 < count < total:
            score = ((part*total-amount*count)**2)/(count*(total-count))
            if score > best:
                best, pivot = score, i
    return {"upper_background":pivot, **remap(image,lambda v:int(v>pivot))}


@operation("integral")
def integral(image):
    table = [[0]*(len(image[0])+1)]
    for row in image:
        value, new = 0, [0]
        for i,pixel in enumerate(row):
            value += pixel
            new.append(table[-1][i+1]+value)
        table.append(new)
    return {"prefix_sums":table}


@operation("adaptive_threshold", radius=integer(1, 8), offset=integer(-255, 255))
def adaptive(image, radius, offset):
    p = integral(image)["prefix_sums"]
    w, h = len(image[0]), len(image)
    def at(x,y):
        x0, y0, x1, y1 = max(0,x-radius), max(0,y-radius), min(w,x+radius+1), min(h,y+radius+1)
        s = p[y1][x1]-p[y0][x1]-p[y1][x0]+p[y0][x0]
        return int((image[y][x]+offset)*(x1-x0)*(y1-y0) >= s)
    return {"image":render(w,h,at)}


@operation("error_diffusion")
def diffuse(image):
    buf = [row[:] for row in image]
    for y,row in enumerate(buf):
        for x,v in enumerate(row):
            bit = int(v >= 127.5)
            err = v-255*bit
            row[x] = bit
            for dx,dy,n in ((1,0,7),(-1,1,3),(0,1,5),(1,1,1)):
                if inside(buf,x+dx,y+dy):
                    buf[y+dy][x+dx] += err*n/16
    return {"image":buf}


@operation("equalize")
def equalize(image):
    bins = histogram(image)
    n = sum(bins)
    lo = next(k for k in bins if k)
    if n == lo:
        return {"image":image}
    c, lut = 0, []
    for count in bins:
        c += count
        lut.append(clip(255*(c-lo)/(n-lo)))
    return remap(image,lambda v:lut[v])


@operation("tone_curve", points=array(array(BYTE,2,2),2,16))
def curve(image, points):
    require(points[0][0] == 0 and points[-1][0] == 255 and
            all(a[0]<b[0] for a,b in zip(points,points[1:])), "Curve must span 0 through 255 in order")
    lut = [0]*256
    for (x0,y0),(x1,y1) in zip(points,points[1:]):
        for i in range(x0,x1+1):
            lut[i] = clip(y0+(y1-y0)*(i-x0)/(x1-x0))
    return remap(image,lambda v:lut[v])


@operation("median")
def median(image):
    return {"image":render(len(image[0]),len(image),lambda x,y: sorted(
        near(image,x+i,y+j) for j in (-1,0,1) for i in (-1,0,1))[4])}


@operation("correlate", kernel=KERNEL, divisor=integer(1,256), bias=integer(-255,255))
def correlate(image, kernel, divisor, bias):
    def at(x,y):
        return clip(sum(kernel[j][i]*near(image,x+i-1,y+j-1) for j in range(3) for i in range(3))/divisor+bias)
    return {"image":render(len(image[0]),len(image),at)}


@operation("sobel")
def sobel(image):
    def at(x,y):
        def p(dx,dy): return near(image,x+dx,y+dy)
        gx = p(1,-1)+2*p(1,0)+p(1,1)-p(-1,-1)-2*p(-1,0)-p(-1,1)
        gy = p(-1,1)+2*p(0,1)+p(1,1)-p(-1,-1)-2*p(0,-1)-p(1,-1)
        return abs(gx)+abs(gy)
    return {"gradient_l1":render(len(image[0]),len(image),at)}


@operation("projections")
def projections(image):
    return {"row_sums":list(map(sum,image)), "column_sums":list(map(sum,zip(*image)))}


@operation("moments")
def moments(image):
    def m(i,j): return sum(v*x**i*y**j for y,r in enumerate(image) for x,v in enumerate(r))
    return {"mass":m(0,0),"x_moment":m(1,0),"y_moment":m(0,1),"xx_moment":m(2,0),
            "xy_moment":m(1,1),"yy_moment":m(0,2)}


FOUR = ((1,0),(-1,0),(0,1),(0,-1))


def expand(image, seeds, match):
    seen = set(seeds)
    q = deque(seen)
    while q:
        x,y = q.popleft()
        for dx,dy in FOUR:
            a,b = x+dx,y+dy
            if inside(image,a,b) and (a,b) not in seen and match(a,b):
                seen.add((a,b))
                q.append((a,b))
    return seen


@operation("components", image=MASK)
def components(image):
    labels = render(len(image[0]),len(image),lambda x,y:0)
    areas = []
    for y,row in enumerate(image):
        for x,v in enumerate(row):
            if v and not labels[y][x]:
                group = expand(image,[(x,y)],lambda i,j:image[j][i] == 1)
                areas.append(len(group))
                for i,j in group:
                    labels[j][i] = len(areas)
    return {"labels":labels,"areas":areas}


@operation("fill_holes", image=MASK)
def holes(image):
    w,h = len(image[0]),len(image)
    edge = [(x,y) for y in range(h) for x in range(w) if (x in (0,w-1) or y in (0,h-1)) and not image[y][x]]
    exterior = expand(image,edge,lambda i,j:not image[j][i])
    return {"image":render(w,h,lambda x,y:int((x,y) not in exterior))}


@operation("cityblock_distance", image=MASK)
def distance(image):
    w,h = len(image[0]),len(image)
    result = render(w,h,lambda x,y:0 if image[y][x] else None)
    q = deque((x,y) for y in range(h) for x in range(w) if image[y][x])
    while q:
        x,y = q.popleft()
        for dx,dy in FOUR:
            i,j = x+dx,y+dy
            if inside(image,i,j) and result[j][i] is None:
                result[j][i] = result[y][x]+1
                q.append((i,j))
    return {"distances":result}


@operation("flood_fill", x=INDEX, y=INDEX, tolerance=BYTE, value=BYTE)
def flood(image, x, y, tolerance, value):
    require(inside(image,x,y), "Seed outside raster")
    group = expand(image,[(x,y)],lambda i,j: abs(image[j][i]-image[y][x]) <= tolerance)
    out = [row[:] for row in image]
    for i,j in group:
        out[j][i] = value
    return {"image":out,"region_pixels":len(group)}


@operation("conway_step", image=MASK)
def life(image):
    def at(x,y):
        n = sum(image[j][i] for j in range(y-1,y+2) for i in range(x-1,x+2)
                if (i,j) != (x,y) and inside(image,i,j))
        return int(n == 3 or (n == 2 and image[y][x] == 1))
    return {"image":render(len(image[0]),len(image),at)}


@operation("line_profile", x0=INDEX, y0=INDEX, x1=INDEX, y1=INDEX)
def profile(image, x0, y0, x1, y1):
    require(inside(image,x0,y0) and inside(image,x1,y1), "Line outside raster")
    dx,dy = abs(x1-x0),-abs(y1-y0)
    sx,sy = (1 if x0<x1 else -1),(1 if y0<y1 else -1)
    err,values = dx+dy,[]
    while True:
        values.append(image[y0][x0])
        if (x0,y0) == (x1,y1): break
        twice = 2*err
        if twice >= dy: err,x0 = err+dy,x0+sx
        if twice <= dx: err,y0 = err+dx,y0+sy
    return {"samples":values}


@operation("remove_vertical_seam")
def seam(image):
    w,h = len(image[0]),len(image)
    require(w>=2, "Need at least two columns")
    energy = sobel(image)["gradient_l1"]
    prev = energy[0][:]
    parents = []
    for y in range(1,h):
        row = [min(range(max(0,x-1),min(w,x+2)), key=lambda i:prev[i]) for x in range(w)]
        prev = [prev[row[x]]+energy[y][x] for x in range(w)]
        parents.append(row)
    path = [min(range(w),key=lambda i:prev[i])]
    cost = prev[path[0]]
    for row in reversed(parents): path.append(row[path[-1]])
    path.reverse()
    return {"image":[row[:x]+row[x+1:] for row,x in zip(image,path)],"seam_x":path,"cost":cost}


@operation("template_match", template=IMAGE)
def match(image, template):
    w, h = len(image[0])-len(template[0])+1,len(image)-len(template)+1
    require(w>=1 and h>=1, "Template exceeds image")
    score = lambda x,y: sum(abs(v-image[y+j][x+i]) for j,row in enumerate(template) for i,v in enumerate(row))
    cost,y,x = min((score(x,y),y,x) for y in range(h) for x in range(w))
    return {"x":x,"y":y,"sum_absolute_error":cost}


@operation("run_encode")
def encode(image):
    runs = []
    for row in image:
        for v in row:
            if runs and runs[-1][0] == v: runs[-1][1] += 1
            else: runs.append([v,1])
    return {"width":len(image[0]),"height":len(image),"runs":runs}


@operation("run_decode", image=None, runs=RUNS, width=SIZE, height=SIZE)
def decode(runs, width, height):
    require(all(0<=v<=255 and n>0 for v,n in runs) and sum(n for _,n in runs)==width*height,
            "Run lengths or values do not fit raster")
    pixels = [v for v,n in runs for _ in range(n)]
    return {"image":[pixels[i:i+width] for i in range(0,len(pixels),width)]}


@operation("pgm_write")
def pgm_write(image):
    # One sample per line also respects Netpbm's 70-column portability rule.
    header = f"P2\n{len(image[0])} {len(image)}\n255\n"
    return {"pgm":header+"".join(str(v)+"\n" for row in image for v in row)}


@operation("pgm_read", image=None, pgm={"type":"string","maxLength":16384})
def pgm_read(pgm):
    require(pgm.isascii(), "Plain PGM requires ASCII text")
    tokens = re.sub(r"#[^\r\n]*"," ",pgm).strip(" \t\r\n\f\v")
    fields = re.split(r"[ \t\n\r\f\v]+",tokens)
    require(len(fields)>=5 and fields[0]=="P2" and all(re.fullmatch(r"[0-9]{1,5}",s) for s in fields[1:]), "Invalid plain PGM")
    w,h,peak,*values = map(int,fields[1:])
    require(1<=w<=48 and 1<=h<=48 and 1<=peak<=65535 and len(values)==w*h and
            all(v<=peak for v in values), "PGM values or dimensions invalid")
    return {"image":[[clip(v*255/peak) for v in values[i:i+w]] for i in range(0,len(values),w)]}


@operation("palette", colors=array(RGB,2,16))
def palette(image, colors):
    def color(v):
        n = v*(len(colors)-1)
        i,r = divmod(n,255)
        return [clip((a*(255-r)+b*r)/255) for a,b in zip(colors[i],colors[min(i+1,len(colors)-1)])]
    return {"rgb":[[color(v) for v in row] for row in image]}


@operation("cooccurrence", dx=OFFSET, dy=OFFSET, levels=integer(2,16))
def cooccurrence(image, dx, dy, levels):
    require(dx or dy, "Offset must be nonzero")
    counts = [[0]*levels for _ in range(levels)]
    for y,row in enumerate(image):
        for x,v in enumerate(row):
            if inside(image,x+dx,y+dy):
                counts[v*levels//256][image[y+dy][x+dx]*levels//256] += 1
    return {"counts":counts,"pairs":sum(map(sum,counts))}


@operation("local_binary_pattern")
def lbp(image):
    neighbors = ((0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1))
    return {"image":render(len(image[0]),len(image),lambda x,y:
                           sum(1<<i for i,(dx,dy) in enumerate(neighbors) if near(image,x+dx,y+dy)>=image[y][x]))}


@operation("perimeter", image=MASK)
def perimeter(image):
    edges = sum(1 for y,r in enumerate(image) for x,v in enumerate(r) if v for dx,dy in FOUR
                if not inside(image,x+dx,y+dy) or not image[y+dy][x+dx])
    return {"edge_units":edges,"area_pixels":sum(map(sum,image))}


RGB_IMAGE = array(array(RGB,1,48),1,48)


@operation("rgb_luma", image=None, rgb=RGB_IMAGE)
def rgb_luma(rgb):
    return {"image":[[(299*r+587*g+114*b+500)//1000 for r,g,b in row] for row in rgb]}


@operation("palette_quantize", image=None, rgb=RGB_IMAGE, colors=array(RGB,1,32))
def quantize(rgb, colors):
    def nearest(color):
        distances = [sum((a-b)**2 for a,b in zip(color,p)) for p in colors]
        i = min(range(len(colors)),key=distances.__getitem__)
        return i,distances[i]
    indices = []
    error = 0
    for row in rgb:
        out = []
        for color in row:
            i,cost = nearest(color)
            out.append(i)
            error += cost
        indices.append(out)
    return {"indices":indices,"squared_error":error}


@operation("indexed_render", image=None, indices=IMAGE, colors=array(RGB,1,256))
def indexed(indices, colors):
    require(all(v<len(colors) for row in indices for v in row),"Palette index out of bounds")
    return {"rgb":[[colors[i][:] for i in row] for row in indices]}


@operation("median_cut", image=None, rgb=RGB_IMAGE, max_colors=integer(1,32))
def median_cut(rgb,max_colors):
    # Split the box with greatest channel spread, tie breaking by population and creation order.
    boxes = [[p for row in rgb for p in row]]
    while len(boxes)<max_colors:
        choices = []
        for i,box in enumerate(boxes):
            spreads = [max(z)-min(z) for z in zip(*box)]
            width = max(spreads)
            if width:
                choices.append((width,len(box),-i,spreads.index(width)))
        if not choices: break
        _,_,neg_idx,axis = max(choices)
        box = sorted(boxes[-neg_idx],key=lambda p:(p[axis],p))
        cut = len(box)//2
        boxes[-neg_idx:-neg_idx+1] = [box[:cut],box[cut:]]
    colors = [[clip(sum(ch)/len(box)) for ch in zip(*box)] for box in boxes]
    return {"colors":colors,"populations":[len(box) for box in boxes]}


@operation("demosaic_rggb")
def demosaic(image):
    require(len(image)>=2 and len(image[0])>=2,"RGGB image needs at least two rows and columns")
    def channel(x,y): return (0,1,1,2)[2*(y%2)+x%2]
    def at(x,y):
        rgb=[]
        for c in range(3):
            if c==channel(x,y):
                rgb.append(image[y][x])
            else:
                values=[image[j][i] for j in range(max(0,y-1),min(len(image),y+2))
                        for i in range(max(0,x-1),min(len(image[0]),x+2)) if channel(i,j)==c]
                rgb.append(clip(sum(values)/len(values)))
        return rgb
    return {"rgb":render(len(image[0]),len(image),at)}


@operation("gray_world", image=None, rgb=RGB_IMAGE)
def gray_world(rgb):
    totals = [sum(p[k] for row in rgb for p in row) for k in range(3)]
    require(min(totals)>0,"Gray-world balancing requires all channels represented")
    all_channels = sum(totals)
    return {"rgb":[[[clip(c*all_channels/(3*totals[k])) for k,c in enumerate(p)] for p in row] for row in rgb]}


@operation("bounding_box", image=MASK)
def bbox(image):
    points=[(x,y) for y,row in enumerate(image) for x,v in enumerate(row) if v]
    if not points: return {"bounds":None}
    xs,ys=zip(*points)
    return {"bounds":{"x":min(xs),"y":min(ys),"width":max(xs)-min(xs)+1,"height":max(ys)-min(ys)+1}}


@operation("binary_morphology", image=MASK, radius=integer(1,4), dilate=integer(0,1))
def morphology(image,radius,dilate):
    w,h=len(image[0]),len(image)
    offsets=[(dx,dy) for dy in range(-radius,radius+1) for dx in range(-radius,radius+1)
             if abs(dx)+abs(dy)<=radius]
    def at(x,y):
        bits=(inside(image,x+dx,y+dy) and image[y+dy][x+dx] for dx,dy in offsets)
        return int(any(bits) if dilate else all(bits))
    return {"image":render(w,h,at)}


@operation("skeletonize", image=MASK)
def skeletonize(image):
    # Zhang-Suen thinning, zero exterior, simultaneous removals per subiteration.
    out = [row[:] for row in image]
    ring = ((0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1))
    while True:
        changed = False
        for phase in (0,1):
            remove=[]
            for y,row in enumerate(out):
                for x,v in enumerate(row):
                    if not v: continue
                    p=[out[y+dy][x+dx] if inside(out,x+dx,y+dy) else 0 for dx,dy in ring]
                    if not 2<=sum(p)<=6 or sum(not p[i] and p[(i+1)%8] for i in range(8))!=1:
                        continue
                    n,e,s,w=p[::2]
                    first, second = (n*e*s, e*s*w) if phase == 0 else (n*e*w, n*s*w)
                    if not first and not second:
                        remove.append((x,y))
            for x,y in remove: out[y][x]=0
            changed |= bool(remove)
        if not changed: return {"image":out}


@operation("euler_number", image=MASK)
def euler(image):
    # 2x2 bit-quad formula for a 4-connected foreground and an 8-connected background.
    count=0
    for y in range(-1,len(image)):
        for x in range(-1,len(image[0])):
            a,b,c,d = [image[j][i] if inside(image,i,j) else 0
                       for i,j in [(x,y),(x+1,y),(x,y+1),(x+1,y+1)]]
            n=a+b+c+d
            count += (n==1) - (n==3) + 2*(n==2 and (a*d or b*c))
    return {"euler_number":count//4}


@operation("mask_svg", image=MASK)
def mask_svg(image):
    spans=[]
    for y,row in enumerate(image):
        x=0
        while x<len(row):
            if not row[x]:
                x+=1
                continue
            start=x
            while x<len(row) and row[x]: x+=1
            spans.append(f"M{start} {y}h{x-start}v1H{start}z")
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {len(image[0])} {len(image)}"><path d="{"".join(spans)}"/></svg>'
    return {"svg":svg}


@operation("bit_planes")
def planes(image):
    return {"planes_lsb_first":[[[v>>k&1 for v in row] for row in image] for k in range(8)]}


@operation("mask_score", image=MASK, other=MASK)
def mask_score(image,other):
    aligned(image,other)
    counts=[0]*4
    for ref,test in zip(image,other):
        for a,b in zip(ref,test): counts[a*2+b]+=1
    tn,fp,fn,tp=counts
    return {"true_positive":tp,"true_negative":tn,"false_positive":fp,"false_negative":fn,
            "intersection_over_union":tp/(tp+fp+fn) if tp+fp+fn else None,
            "dice":2*tp/(2*tp+fp+fn) if tp+fp+fn else None}


@operation("kuwahara", radius=integer(1,3))
def kuwahara(image,radius):
    # Four equally sized replicated-border quadrants contain the center pixel.
    def at(x,y):
        best=None
        for dy,dx in ((-1,-1),(-1,1),(1,-1),(1,1)):
            v=[near(image,x+dx*i,y+dy*j) for j in range(radius+1) for i in range(radius+1)]
            score=len(v)*sum(a*a for a in v)-sum(v)**2
            if best is None or score<best[0]: best=(score,sum(v),len(v))
        return clip(best[1]/best[2])
    return {"image":render(len(image[0]),len(image),at)}


@operation("aligned_binning", tile_width=SIZE,tile_height=SIZE)
def binning(image,tile_width,tile_height):
    w,h = len(image[0]),len(image)
    def at(x,y):
        col,row = x*tile_width,y*tile_height
        values = [image[j][i] for j in range(row,min(h,row+tile_height))
                  for i in range(col,min(w,col+tile_width))]
        return clip(sum(values)/len(values))
    return {"image":render((w+tile_width-1)//tile_width,(h+tile_height-1)//tile_height,at)}

# Pocket registration of the original bounded H-branch operations.
DESCRIPTIONS={'raster.crop': 'Crop a bounded grayscale raster grid', 'raster.orient': 'Apply the EXIF orientation transform', 'raster.resize_bilinear': 'Resize grayscale pixels with bilinear interpolation', 'raster.pad': 'Add a constant-value raster border', 'raster.tile': 'Repeat a raster pattern to supplied dimensions', 'raster.composite': 'Blend aligned grayscale images using a byte mask', 'raster.absolute_difference': 'Measure and render aligned pixelwise absolute differences', 'raster.threshold': 'Create a binary mask using a fixed cutoff', 'raster.otsu': 'Compute an Otsu cutoff and binary mask', 'raster.integral': 'Construct an integral image prefix sum table', 'raster.adaptive_threshold': 'Compute a local-mean threshold mask', 'raster.error_diffusion': 'Convert grayscale to binary using error diffusion', 'raster.equalize': 'Apply grayscale histogram equalization', 'raster.tone_curve': 'Apply a piecewise-linear grayscale tone curve', 'raster.median': 'Apply a 3-by-3 replicated-border median filter', 'raster.correlate': 'Apply a bounded fixed 3-by-3 pixel correlation kernel', 'raster.sobel': 'Calculate Sobel L1 edge magnitude', 'raster.projections': 'Calculate row and column intensity sums', 'raster.moments': 'Calculate raw raster intensity moments', 'raster.components': 'Label 4-connected mask components', 'raster.fill_holes': 'Fill enclosed background holes in a binary mask', 'raster.cityblock_distance': 'Calculate nearest foreground Manhattan distances', 'raster.flood_fill': 'Fill a connected region by grayscale tolerance', 'raster.conway_step': 'Calculate one finite-grid Conway cellular automaton step', 'raster.line_profile': 'Sample intensities along a discrete line', 'raster.remove_vertical_seam': 'Remove one minimum-energy vertical raster seam', 'raster.template_match': 'Find minimum-error alignment of a supplied small pixel template', 'raster.run_encode': 'Run-length encode a bounded grayscale raster', 'raster.run_decode': 'Decode bounded grayscale run lengths', 'raster.pgm_write': 'Serialize grayscale pixels as plain ASCII PGM', 'raster.pgm_read': 'Parse bounded plain ASCII PGM into normalized pixels', 'raster.palette': 'Map grayscale through a supplied color gradient', 'raster.cooccurrence': 'Count quantized grayscale neighbor co-occurrences', 'raster.local_binary_pattern': 'Calculate local binary texture patterns', 'raster.perimeter': 'Measure mask pixel area and exposed edge perimeter', 'raster.rgb_luma': 'Convert supplied RGB pixels to grayscale luma', 'raster.palette_quantize': 'Quantize RGB pixels to a supplied palette', 'raster.indexed_render': 'Convert bounded palette indices to RGB pixels', 'raster.median_cut': 'Build a bounded RGB palette by median cut', 'raster.demosaic_rggb': 'Bilinear demosaic of a small supplied RGGB raster', 'raster.gray_world': 'Apply gray-world balance to supplied RGB pixels', 'raster.bounding_box': 'Find the bounding box of foreground pixels', 'raster.binary_morphology': 'Erode or dilate a binary mask with a diamond kernel', 'raster.skeletonize': 'Thin a binary mask with Zhang-Suen iterations', 'raster.euler_number': 'Compute 4-connected mask Euler characteristic', 'raster.mask_svg': 'Render a binary mask as editable static SVG', 'raster.bit_planes': 'Split grayscale bytes into eight bit planes', 'raster.mask_score': 'Compute confusion counts and overlap of two masks', 'raster.kuwahara': 'Apply bounded Kuwahara edge-preserving smoothing', 'raster.aligned_binning': 'Average aligned rectangular blocks of pixels'}

def routes():
    from pocket_executor import Route
    return {r:Route(desc,"Pocket H branch reviewed offline raster","local_compute",lambda a,_,r=r:compute(r,a),lambda a,r=r:checked_args(r,a),input_schema=input_schema(r)) for r,desc in DESCRIPTIONS.items()}
