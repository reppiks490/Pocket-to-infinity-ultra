"""Numerical cross-check of every bundled Feather shape against Chromium SVG.

Run in a scrubbed network namespace. No server, file navigation, external data,
SVG markup insertion or precomputed geometry fixtures are needed.
"""
import json
from pathlib import Path
import shutil
import subprocess

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[1]
GENERATE = r"""
import assert from 'node:assert/strict'
import {symbols} from './symbols.mjs'
import {strokes} from './glyphs.mjs'

const records = Object.entries(symbols).map(([slug, shapes]) => {
  const original = structuredClone(shapes)
  const parts = shapes.map(pair => strokes([pair]))
  assert.deepEqual(strokes(shapes), parts.flat(), slug + ' combined geometry')
  assert.deepEqual(shapes, original, slug + ' input mutation')
  return [slug, original, parts]
})
assert.equal(records.length, 266)
console.log(JSON.stringify(records))
"""

MEASURE = r"""
records => {
  const ns = 'http://www.w3.org/2000/svg'
  const root = document.createElementNS(ns, 'svg')
  root.setAttribute('viewBox', '0 0 24 24')
  document.body.append(root)
  const allowed = {
    line: ['x1 x2 y1 y2'], circle: ['cx cy r'], ellipse: ['cx cy rx ry'],
    rect: ['height width x y', 'height rx ry width x y'],
    polyline: ['points'], polygon: ['points'], path: ['d']
  }
  const number = /^(?:\d+(?:\.\d+)?|\.\d+)$/
  const points = /^[\d,. ]+$/
  const path = /^[MmLlAaCcHhVvSsZz\d. -]+$/
  const stats = {icons: records.length, shapes: 0, strokes: 0, vertices: 0, dots: 0,
                 browserSamples: 0, polylineSamples: 0, max: {}}
  function record(name, value, where) {
    if (!Number.isFinite(value)) throw Error(where + ' non-finite ' + name)
    if (!stats.max[name] || stats.max[name].value < value)
      stats.max[name] = {value, where}
  }
  function distanceSquared(x, y, [a,b,dx,dy,len2]) {
    const t = len2 ? Math.min(1, Math.max(0, ((x-a)*dx + (y-b)*dy) / len2)) : 0
    return (x-a-t*dx)**2 + (y-b-t*dy)**2
  }
  for (const [slug, shapes, parts] of records) {
    for (const [index, [tag, attrs]] of shapes.entries()) {
      const id = slug + '/' + index + '/' + tag
      if (!Object.hasOwn(allowed, tag) ||
          !allowed[tag].includes(Object.keys(attrs).sort().join(' ')))
        throw Error(id + ' unexpected SVG element or fields')
      const node = document.createElementNS(ns, tag)
      // Chromium measures tiny circles and rounded boxes with coarse chords.
      // Magnify those numeric primitives before measurement, then normalize.
      const factor = ['circle','ellipse','rect'].includes(tag) ? 1024 : 1
      for (const [key, value] of Object.entries(attrs)) {
        const grammar = key === 'd' ? path : key === 'points' ? points : number
        if (typeof value !== 'string' || !grammar.test(value))
          throw Error(id + ' non-geometry value')
        node.setAttribute(key, factor === 1 ? value : String(Number(value)*factor))
      }
      root.append(node)
      const length = node.getTotalLength() / factor
      // Feather uses zero-length round-capped lines for four division dots.
      const dot = tag === 'line' && attrs.x1 === attrs.x2 && attrs.y1 === attrs.y2
      if (dot) stats.dots++
      if (dot ? length !== 0 : !(length > 0 && length < 1000))
        throw Error(id + ' invalid SVG length')
      const strokes = parts[index]
      const expected = tag === 'path' ? attrs.d.match(/[Mm]/g).length : 1
      if (strokes.length !== expected) throw Error(id + ' lost or joined subpath')
      stats.shapes++
      stats.strokes += strokes.length
      const segments = []
      let actual = 0
      for (const line of strokes) {
        if (line.length < 2 || line.some(p => p.length !== 2 || !p.every(Number.isFinite)))
          throw Error(id + ' invalid points')
        stats.vertices += line.length
        for (let i=1; i<line.length; ++i) {
          const [a,b] = line[i-1], dx = line[i][0]-a, dy = line[i][1]-b
          segments.push([a,b,dx,dy,dx*dx+dy*dy])
          actual += Math.hypot(dx,dy)
        }
      }
      record('lengthDifference', Math.abs(actual-length), id)
      if (!dot) record('relativeLengthDifference', Math.abs(actual-length)/length, id)
      // First direction catches missing strokes. Compare each browser point to
      // a projection onto the nearest segment of this specific source shape.
      const count = Math.ceil(length / .08)
      const samples = []
      for (let i=0; i<=count; ++i) {
        const pt = dot ? {x:node.x1.baseVal.value, y:node.y1.baseVal.value} :
          node.getPointAtLength(length*factor*i/count)
        const x = pt.x/factor, y = pt.y/factor
        samples.push([x,y])
        let nearest = Infinity
        for (const segment of segments)
          nearest = Math.min(nearest, distanceSquared(x, y, segment))
        record('svgToPolyline', Math.sqrt(nearest), id)
      }
      stats.browserSamples += samples.length
      // Reverse direction catches spurious strokes and bridges. Use discrete
      // samples so two disconnected SVG subpaths are never joined by the test.
      for (const [a,b,dx,dy,len2] of segments) {
        const n = Math.max(1, Math.ceil(Math.sqrt(len2) / .2))
        for (let i=0; i<=n; ++i) {
          const x = a+dx*i/n, y = b+dy*i/n
          let nearest = Infinity
          for (const [u,v] of samples)
            nearest = Math.min(nearest, (x-u)**2 + (y-v)**2)
          record('polylineToSvgSample', Math.sqrt(nearest), id)
        }
        stats.polylineSamples += n+1
      }
      node.remove()
    }
  }
  return stats
}
"""


def main():
    records = json.loads(subprocess.check_output(
        ['node', '--input-type=module', '-e', GENERATE], cwd=ROOT, timeout=30))
    requests = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'),
                                     args=['--disable-background-networking'])
        context = browser.new_context(offline=True, service_workers='block')
        context.on('request', lambda request: requests.append(request.url))
        result = context.new_page().evaluate(MEASURE, records)
        result.update(chromium=browser.version, requests=len(requests))
        browser.close()
    if requests or result['shapes'] != 728 or result['strokes'] != 773 or result['dots'] != 4:
        raise AssertionError(result)
    # Differences are in the original 24-unit viewBox, except relative length.
    # Sample distances include browser rounding and, in reverse, sample spacing.
    # Closed, compound paths accumulate small arc-length losses at each bend.
    # Require both an absolute cap and a tighter 0.3% per-shape relative cap.
    limits = dict(lengthDifference=.14, relativeLengthDifference=.003,
                  svgToPolyline=.015, polylineToSvgSample=.09)
    for name, limit in limits.items():
        if result['max'][name]['value'] > limit:
            raise AssertionError(result)
    print(json.dumps(dict(result, limits=limits), sort_keys=True))


if __name__ == '__main__':
    main()
