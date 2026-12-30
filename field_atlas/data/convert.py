"""Rebuild the bundled factual data from reviewed original files in an offline folder.

The normal Atlas needs only the processed JSON files. No network or pip needed.
Usage: python3 -I -B convert.py SOURCE_DIR NEW_OUTPUT_DIR
"""
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import sys
from zipfile import ZipFile

PINS = {
    "cities15000.zip": "4acc42e5dceb6354b4dcb726a6fff6bd36ffdcddf0397880f495346c6fd529a3",
    "admin1CodesASCII.txt": "f8f097f17c62ce2d751a235be3cae5ca5d099c5794d8eab3afb0385f08f05813",
    "countryInfo.txt": "79f8f59ea01cbb40438bf1856dd6c2ff201f03f8fc72d0530b2646aaf603ef04",
    "land.zip": "1926c621afd6ac67c3f36639bb1236134a48d82226dc675d3e3df53d02d2a3de",
    "lakes.zip": "f2eed3c738a93010770acb0ba44273ea6a83b053641588bc902d9d6fd1cdafcb",
    "iau-facts.txt": "84fac0c90f1b19abc491c2793469e0caa7b003ad1bc93a790ca41147010d0eb0",
    "jpl-table.html": "9f7b30ca81cc548a879565bb3f70e6899a38ff5877cb1ff16bb04892f9c4d742",
    "jpl-elements.json": "9d6474418e2720f7afb9698750f910c0731cbbf5e1c08d89e89090d2735be5a8",
}


def source(name):
    path = Path(sys.argv[1]) / name
    if path.is_symlink() or path.stat().st_size > 10_000_000:
        raise ValueError("invalid data file")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != PINS[name]:
        raise ValueError("different source edition: " + name)
    return data


def table(raw):
    return [row.split("\t") for row in raw.decode().splitlines() if row and not row.startswith("#")]


def gazetteer():
    # Columns are documented in the adjacent SOURCES file.
    countries = {r[0]: [r[4], r[5], r[8], r[10], r[15], r[17], r[1]]
                 for r in table(source("countryInfo.txt"))}
    regions = {r[0]: r[1] for r in table(source("admin1CodesASCII.txt"))}
    with ZipFile(io.BytesIO(source("cities15000.zip"))) as archive:
        rows = table(archive.read("cities15000.txt"))
    zones = sorted({r[17] for r in rows})
    towns = []
    for row in rows:
        num, name, ascii_name, aliases, lat, lon, _, kind, country, _, region = row[:11]
        if kind in {"PPLQ", "PPLH", "PPLW"} or "DUPLICATE OF" in name:
            continue
        pop = int(row[14])
        if country not in countries or not -90 <= float(lat) <= 90 or not -180 <= float(lon) <= 180:
            raise ValueError("invalid geographic row")
        # Keep transliterations and a bounded multilingual subset for large centres.
        more = []
        if pop >= 350_000 or kind == "PPLC":
            seen = {name.casefold(), ascii_name.casefold()}
            for alias in sorted(aliases.split(","), key=lambda a: (len(a), a)):
                if 2 <= len(alias) <= 48 and alias.casefold() not in seen and not alias.isascii():
                    more.append(alias)
                    seen.add(alias.casefold())
                    if len(more) == 20:
                        break
        towns.append([int(num), name, country, region, round(float(lat) * 100000),
                      round(float(lon) * 100000), zones.index(row[17]), pop, kind,
                      ascii_name if ascii_name != name else "", more])
    towns.sort(key=lambda t: (-t[7], t[0]))
    if len({t[0] for t in towns}) != len(towns):
        raise ValueError("duplicate geographic identity")
    return {"countries": countries, "regions": regions, "zones": zones, "cities": towns}


def rings(layer):
    with ZipFile(io.BytesIO(source(layer + ".zip"))) as archive:
        data = archive.read(f"ne_110m_{layer}.shp")
    output = []
    pos = 100
    while pos < len(data):
        size = struct.unpack_from(">I", data, pos + 4)[0] * 2
        pos += 8
        if struct.unpack_from("<I", data, pos)[0] != 5:
            raise ValueError("expected polygons")
        n, m = struct.unpack_from("<2I", data, pos + 36)
        breaks = [*struct.unpack_from(f"<{n}I", data, pos + 44), m]
        points = [struct.unpack_from("<dd", data, pos + 44 + 4 * n + 16 * i) for i in range(m)]
        for start, end in zip(breaks, breaks[1:]):
            output.append([[round(x, 4), round(y, 4)] for x, y in points[start:end]])
        pos += size
    return output


def sky():
    stars = []
    for l in source("iau-facts.txt").decode().splitlines():
        if not l or l[0] in "#$":
            continue
        mag = l[80:86].strip()
        stars.append([l[:18].strip(), l[18:36].strip(), l[61:64].strip(),
                      float(l[103:114]), float(l[114:125]), None if mag == "_" else float(mag),
                      l[88], l[36:49].strip()])
    if (Path(sys.argv[1]) / "jpl-elements.json").exists():
        elements = json.loads(source("jpl-elements.json"))
    else:
        elements = {}
        text = re.sub(r"<[^>]*>", " ", source("jpl-table.html").decode())
        lines = text.split("Table 1", 1)[1].split("Table 2a", 1)[0].splitlines()
        for i, line in enumerate(lines):
            match = re.match(r"^(Mercury|Venus|EM Bary|Mars|Jupiter|Saturn|Uranus|Neptune)\s+(.*)$", line)
            if match and not match[2].startswith("="):
                elements[match[1]] = [list(map(float, text.split())) for text in (match[2], lines[i + 1])]
    if len(stars) != 451 or len(elements) != 8 or any(len(t) != 6 for v in elements.values() for t in v):
        raise ValueError("review changed coordinates or elements")
    return {"stars": stars, "orbits": elements}


if __name__ == "__main__":
    files = {"places": gazetteer(), "earth": {k: rings(k) for k in ("land", "lakes")}, "sky": sky()}
    dest = Path(sys.argv[2])
    dest.mkdir()
    for key, value in files.items():
        b = (json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n").encode()
        (dest / (key + ".json")).write_bytes(b)
        print(key, {k: len(v) for k, v in value.items()}, len(b), hashlib.sha256(b).hexdigest())
