import assert from 'node:assert/strict'
import { temporal } from '../temporal.mjs'

const list = (n, f) => Array.from({ length: n }, (_, i) => f(i))
const routes = new Map(temporal.map(r => [r.id.replace(/^signal\./, ''), r]))
assert.equal(routes.size, 16)
const exercised = new Set()
function run(name, input) {
  exercised.add(name)
  const snapshot = JSON.stringify(input)
  const result = routes.get(name).run(input)
  assert.equal(JSON.stringify(input), snapshot, name + ' changed input')
  return result
}
function close(a, b, tol = 1e-10) {
  assert.ok(Number.isFinite(a) && Math.abs(a - b) <= tol, [a, b, tol].join(' / '))
}
function near(a, b, tol) {
  assert.equal(a.length, b.length)
  a.forEach((v, i) => close(v, b[i], tol))
}
function rejects(name, override, re) {
  assert.throws(() => routes.get(name).run({ ...routes.get(name).example, ...override }), re)
}
for (const r of temporal) {
  for (const schema of [r.input, r.output]) {
    assert.equal(schema.type, 'object')
    assert.equal(schema.additionalProperties, false)
  }
  const answer = r.run(r.example)
  assert.deepEqual(r.run(r.example), answer)
  assert.deepEqual(Object.keys(answer).sort(), Object.keys(r.output.properties).sort())
  assert.doesNotMatch(JSON.stringify(answer), /null/)
}

assert.deepEqual(run('hampel', { values: [2, 2, 8, 2, 2, -9, 2, 2], radius: 2, threshold: 3 }),
  { values: Array(8).fill(2), indices: [2, 5] })
assert.deepEqual(run('hampel', { values: [1, 2, 3, 4, 5], radius: 2, threshold: 3 }).indices, [])
assert.deepEqual(run('hampel', { values: [99, 1, 1, 1, 1], radius: 2, threshold: 3 }).indices, [0])
rejects('hampel', { radius: 4 }, /window/)

const linear = run('detrend', { values: list(8192, i => 1e12 - 0.25 * i) })
close(linear.intercept, 1e12)
close(linear.slope, -0.25)
near(linear.values, Array(8192).fill(0))
const residual = run('detrend', { values: [4, -2, 4, 3, 0, 2] }).values
close(residual.reduce((a, v) => a + v, 0), 0)
close(residual.reduce((a, v, i) => a + i * v, 0), 0)

const grid = run('resample', { times: [-1, -0.2, 0, 0.5, 1.1],
  values: [1, 2.6, 3, 4, 5.2], sampleRate: 2, maxGap: 0.8 })
near(grid.values, [1, 2, 3, 4, 5])
near(grid.times, [-1, -0.5, 0, 0.5, 1])
rejects('resample', { times: [0, 0, 0.1] }, /strictly/)
rejects('resample', { maxGap: 0.2 }, /maxGap/)
rejects('resample', { sampleRate: 1e8 }, /grid/)
rejects('resample', { times: [1e12 - 0.0001220703125, 1e12], values: [1, 2], sampleRate: 1e7 }, /precision/)
rejects('resample', { values: [1, 2] }, /length/)

// Independent slow prominence reference. Walk to the nearest strictly higher point,
// then greedily reject candidates too close to a stronger accepted peak.
function oracle(x, distance, minimum) {
  const list = []
  for (let i = 1; i < x.length; i++) {
    if (x[i - 1] >= x[i]) continue
    let j = i
    while (x[j + 1] === x[i]) j++
    if (j === x.length - 1 || x[j + 1] > x[i]) continue
    let lo = x[i], hi = x[i]
    for (let k = i - 1; k >= 0 && x[k] <= x[i]; k--) lo = Math.min(lo, x[k])
    for (let k = j + 1; k < x.length && x[k] <= x[i]; k++) hi = Math.min(hi, x[k])
    const prominence = x[i] - Math.max(lo, hi)
    if (prominence >= minimum) list.push({ i: Math.floor((i + j) / 2), prominence })
  }
  const accepted = []
  for (const p of list.sort((a, b) => x[b.i] - x[a.i] || a.i - b.i)) {
    if (accepted.every(q => Math.abs(p.i - q.i) >= distance)) accepted.push(p)
  }
  return accepted.sort((a, b) => a.i - b.i)
}
let seed = 422
const next = () => (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0)
for (let k = 0; k < 400; k++) {
  const x = list(4 + next() % 95, () => Math.floor(next() / 2 ** 28) - 8)
  const d = 1 + next() % 9, p = next() % 6
  const out = run('peaks', { values: x, sampleRate: 20, minDistance: d, minProminence: p })
  const expected = oracle(x, d, p)
  assert.deepEqual(out.indices, expected.map(e => e.i))
  assert.deepEqual(out.times, expected.map(e => e.i / 20))
  assert.deepEqual(out.prominences, expected.map(e => e.prominence))
  assert.deepEqual(out.heights, expected.map(e => x[e.i]))
}
const equal = run('peaks', { values: [0, 9, 9, 0, 9, 0, 9, 9], sampleRate: 1, minDistance: 4, minProminence: 1 })
assert.deepEqual(equal.indices, [1])

// Cubic and quadratic recovery, including derivatives at both non-centered edges.
for (const degree of [2, 3]) {
  const f = t => 2 * t ** degree + 5 * t - 7
  const df = t => 2 * degree * t ** (degree - 1) + 5
  const ddf = t => 2 * degree * (degree - 1) * t ** (degree - 2)
  for (const radius of [2, 4, 32, 64]) {
    for (const [derivative, expected] of [f, df, ddf].entries()) {
      const data = fn => list(133, j => fn(j / 20 - 2))
      const result = run('savgol', { values: data(f), radius, sampleRate: 20, degree, derivative })
      near(result.values, data(expected), 1e-8)
    }
  }
}
const impulse = run('savgol', { values: [0, 0, 0, 0, 1, 0, 0, 0, 0], radius: 2, sampleRate: 1, degree: 2, derivative: 0 })
near(impulse.values.slice(2, -2), [-3 / 35, 12 / 35, 17 / 35, 12 / 35, -3 / 35])
rejects('savgol', { radius: 9 }, /window/)

const sine = (frequency, i) => Math.sin(2 * Math.PI * i * frequency / 1024)
const mixture = list(2048, i => sine(32, i) + sine(128, i) + sine(400, i))
for (const [kind, cutoff, upper, keep] of [
  ['lowpass', 80, null, 32], ['highpass', 250, null, 400], ['bandpass', 80, 176, 128]
]) {
  const result = run('fir', { kind, cutoff, ...(upper ? { upperCutoff: upper } : {}),
    taps: 127, sampleRate: 1024, values: mixture })
  near(result.coefficients, [...result.coefficients].reverse())
  close(result.coefficients.reduce((a, b) => a + b, 0), kind === 'lowpass' ? 1 : 0)
  near(result.values.slice(64, -64), list(1920, i => sine(keep, i + 64)), 0.0005)
}
rejects('fir', { taps: 8 }, /odd/)
rejects('fir', { cutoff: 50 }, /Nyquist/)
rejects('fir', { kind: 'bandpass' }, /upperCutoff/)
rejects('fir', { upperCutoff: 25 }, /upperCutoff/)
rejects('fir', { kind: 'bandpass', upperCutoff: 15.00001 }, /narrow/)

const hum = list(2048, i => 3 + sine(128, i))
const cleaned = run('notch', { values: hum, sampleRate: 1024, frequency: 128, quality: 5 })
near(cleaned.values.slice(1024), Array(1024).fill(3))
rejects('notch', { frequency: 100 }, /Nyquist/)
const decimated = run('decimate', { values: list(2049, i => sine(32, i) + sine(320, i)), sampleRate: 1024, factor: 4 })
assert.equal(decimated.sampleRate, 256)
assert.equal(decimated.values.length, 513)
near(decimated.values.slice(12, -12), list(489, i => sine(32, 4 * (i + 12))), 0.0005)
rejects('decimate', { factor: 9 }, /factor/)

const events = run('events', { values: [5, 3, 4, 2, 6, 1, 5, 7, 3], high: 5, low: 2, minSamples: 2 })
assert.deepEqual(events, { starts: [0, 6], ends: [3, 9], maxima: [5, 7] })
rejects('events', { high: 1 }, /high/)

const a = list(256, () => next() / 2 ** 32), b = Array(9).fill(3).concat(a.slice(0, -9).map(x => 3 + 4 * x))
for (const [values, reference, sign] of [[a, b, -1], [b, a, 1]]) {
  const result = run('delay', { values, reference, maxLag: 15, sampleRate: 100 })
  assert.equal(result.overlap, 247)
  assert.equal(result.lag, sign * 9)
  close(result.seconds, sign * 0.09)
  close(result.correlation, 1)
}
rejects('delay', { maxLag: 4 }, /maxLag/)
rejects('delay', { reference: Array(7).fill(8) }, /overlap/)
rejects('delay', { reference: Array(6).fill(8) }, /length/)
const rms = run('rms', { values: [0, -3, 4, 1e40, 3, 4], window: 2 }).values
near(rms.slice(0, 3), [0, Math.sqrt(4.5), Math.sqrt(12.5)])
close(rms.at(-1), Math.sqrt(12.5))
rejects('rms', { window: 5 }, /window/)

const crossings = run('crossings', { values: [0, -3, 1, 0, 1, 0, 0, -1, 0], level: 0, sampleRate: 2 })
assert.deepEqual(crossings, { times: [0.875, 2.75], directions: [1, -1] })
const pulse = run('integrate', { values: [3, -1, 0, 5], times: [1, 5, 8, 10] })
assert.deepEqual(pulse, { values: [0, 4, 2.5, 7.5], area: 7.5, absoluteArea: 11.5 })
rejects('integrate', { times: [1, 0, 2] }, /strictly/)

const fit = run('calibrate', { values: [1, 2, 3], reference: [9, 4, 5] })
close(fit.gain, -2)
close(fit.offset, 10)
near(fit.values, [8, 6, 4])
close(fit.rmse, Math.sqrt(2))
rejects('calibrate', { values: [1, 1, 1, 1] }, /variation/)
rejects('calibrate', { values: [1, 2, 3] }, /length/)

const tiny = [0, 1e-250, 3e-250, 2e-250, -1e-250]
const calibrated = run('calibrate', { values: tiny, reference: tiny.map(v => v * 8) })
close(calibrated.gain, 8)
close(run('delay', { values: tiny, reference: tiny, sampleRate: 50, maxLag: 1 }).correlation, 1)
const epoch = 1700000000
const epochGrid = run('resample', { values: [1, 2, 3, 4], times: [epoch, epoch + 0.1, epoch + 0.2, epoch + 0.3],
  sampleRate: 10, maxGap: 0.1 })
near(epochGrid.values, [1, 2, 3, 4])
rejects('resample', { sampleRate: 1 }, /two observations/)

const template = [-1, 2, 3, 1, 0]
const matched = run('match', { values: [...template, 0, 0, 0, ...template.map(v => v * 2 + 7)],
  reference: template, sampleRate: 8, minCorrelation: 0.9999, minDistance: 3 })
assert.deepEqual(matched.indices, [0, 8])
near(matched.correlations, [1, 1])
near(matched.times, [0, 1])
const flat = run('match', { values: Array(500).fill(1), reference: template, sampleRate: 1, minCorrelation: 0, minDistance: 1 })
assert.deepEqual(flat.indices, [])
rejects('match', { reference: Array(4).fill(1) }, /vary/)
rejects('match', { reference: Array(9).fill(1) }, /exceeds/)
assert.equal(routes.get('match').input.properties.reference.maxItems, 1024)
const long = list(8192, () => next() / 2 ** 32)
const clipped = run('match', { values: long, reference: long.slice(1234, 2258),
  sampleRate: 50, minCorrelation: 0.9999, minDistance: 1 })
assert.deepEqual(clipped.indices, [1234])

assert.deepEqual(run('warp', { values: [1, 2, 2, 3], reference: [1, 2, 3], radius: 1 }),
  { values: [1, 2, 3], mapping: [0, 1.5, 3], steps: 4, rmse: 0 })
rejects('warp', { radius: 0 }, /radius/)
assert.equal(routes.get('warp').input.properties.radius.maximum, 128)
const aligned = run('warp', { values: long, reference: long.slice(), radius: 128 })
assert.equal(aligned.steps, 8192)
assert.deepEqual(aligned.values, long)
assert.equal(aligned.rmse, 0)

// Enumerate every monotone path in the corridor on short independent examples.
function exhaustive(x, y, r, i = 0, j = 0) {
  if (i >= x.length || j >= y.length || Math.abs(i - j) > r) return Infinity
  const cost = (x[i] - y[j]) ** 2
  if (i === x.length - 1 && j === y.length - 1) return cost
  return cost + Math.min(exhaustive(x, y, r, i + 1, j), exhaustive(x, y, r, i, j + 1),
    exhaustive(x, y, r, i + 1, j + 1))
}
for (let trial = 0; trial < 200; trial++) {
  const x = list(2 + next() % 5, () => next() % 7), y = list(2 + next() % 5, () => next() % 7)
  const radius = Math.max(next() % 3, Math.abs(x.length - y.length))
  const result = run('warp', { values: x, reference: y, radius })
  close(result.steps * result.rmse ** 2, exhaustive(x, y, radius))
  assert.equal(result.mapping.length, y.length)
  assert.ok(result.mapping.every((v, j) => Math.abs(v - j) <= radius && (!j || v >= result.mapping[j - 1])))
  assert.ok(result.steps <= x.length + y.length - 1 && result.steps >= Math.max(x.length, y.length))
}
// Reproduce the three-step example from TEMPORAL.md.
const regular = run('resample', { times: [0,1,2,3,4,5,6,7,8,9.1,10], values: [0,0,99,0,0,5,6,5,0,0,0],
  sampleRate: 1, maxGap: 1.2 })
const repaired = run('hampel', { values: regular.values, radius: 2, threshold: 3 })
assert.deepEqual(repaired.indices, [2])
assert.deepEqual(run('events', { values: repaired.values, high: 5, low: 1, minSamples: 2 }),
  { starts: [5], ends: [8], maxima: [6] })
assert.equal(exercised.size, 16)
console.log('PASS 16 temporal operations, 400 brute-force prominence and 200 exhaustive path checks, polynomial derivatives, filter selectivity, boundary and refusal cases')
