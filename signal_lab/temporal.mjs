// First-party, deterministic time-domain operations. Units are samples, Hz and seconds.
// The dispatcher validates both closed contracts. Kernels check cross-field constraints.
const LIMIT = 8192
const num = (minimum = -1e300, maximum = 1e300) => ({ type: 'number', minimum, maximum })
const int = (minimum, maximum) => ({ type: 'integer', minimum, maximum })
const choice = (...options) => ({ type: 'string', enum: options, minLength: 1, maxLength: 20 })
const array = (items, minItems = 0) => ({ type: 'array', items, minItems, maxItems: LIMIT })
const schema = (properties, required = Object.keys(properties)) =>
  ({ type: 'object', properties, required, additionalProperties: false })
const samples = (min = 2) => array(num(-1e50, 1e50), min)
const values = samples()
const sampleRate = num(1e-6, 1e9)
const times = array(num(-1e12, 1e12), 2)
const series = array(num(), 1)
const indices = array(int(0, LIMIT - 1))
const decimal = array(num())
const wave = [0, 1, 0, -1, 0, 1, 0, -1, 0]
const seq = (n, fn) => Array.from({ length: n }, (_, i) => fn(i))
const check = (ok, message) => { if (!ok) throw new RangeError(message) }
const square = x => x * x
const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x))
function median(xs) {
  xs.sort((a, b) => a - b)
  const mid = xs.length >> 1
  return xs.length % 2 ? xs[mid] : (xs[mid - 1] + xs[mid]) / 2
}
function checkTimes(xs, ts, maxGap = Infinity) {
  check(xs.length === ts.length, 'times and values must have the same length')
  for (let i = 1; i < ts.length; i++) {
    const dt = ts[i] - ts[i - 1]
    check(dt > 0, 'times must strictly increase')
    // Allow at most a timestamp rounding interval, capped at 0.01% of maxGap.
    const rounding = Math.min(maxGap * 1e-4, 2 * Number.EPSILON * (Math.abs(ts[i]) + Math.abs(ts[i - 1]) + dt))
    check(dt <= maxGap + rounding, 'gap exceeds maxGap')
  }
}

// Orthogonal polynomials on a symmetric grid. Reuse the full window at each boundary,
// evaluating the fit off center so the same low-order polynomial is preserved there.
function localPolynomial({ values: x, radius: r, degree, derivative, sampleRate: fs }) {
  const width = 2 * r + 1
  check(width <= x.length, 'polynomial window exceeds signal length')
  const u = seq(width, j => (j - r) / r)
  const sum = a => a.reduce((s, v) => s + v, 0)
  const m2 = sum(u.map(square)) / width
  const c3 = sum(u.map(v => v ** 4)) / (width * m2)
  const basis = [u, u.map(v => v * v - m2), u.map(v => v * (v * v - c3))]
  const norm = basis.map(p => sum(p.map(square)))
  const weights = seq(width, j => {
    const t = u[j]
    const terms = derivative === 0 ? [t, t * t - m2, t ** 3 - c3 * t]
      : derivative === 1 ? [1, 2 * t, 3 * t * t - c3] : [0, 2, 6 * t]
    return seq(width, k => {
      let w = derivative ? 0 : 1 / width
      for (let p = 0; p < degree; p++) w += terms[p] * basis[p][k] / norm[p]
      return w * (fs / r) ** derivative
    })
  })
  return { values: seq(x.length, i => {
    const start = clamp(i - r, 0, x.length - width)
    const row = weights[i - start]
    let total = derivative === 0 ? x[i] : 0
    for (let j = 0; j < width; j++) total += row[j] * (x[start + j] - x[i])
    return total
  }) }
}

// Windowed sinc. Normalize each low-pass to unity at DC before spectral inversion.
// A high-pass or band-pass also gets unity gain at its chosen test frequency.
function design(taps, kind, lower, upper) {
  const r = (taps - 1) / 2
  function low(f) {
    const h = seq(taps, j => {
      const k = j - r, a = Math.PI * k / r
      return (k ? Math.sin(2 * f * Math.PI * k) / (Math.PI * k) : 2 * f)
        * (0.42 + 0.5 * Math.cos(a) + 0.08 * Math.cos(2 * a))
    })
    const dc = h.reduce((s, v) => s + v, 0)
    return h.map(v => v / dc)
  }
  const base = low(lower)
  if (kind === 'lowpass') return base
  const top = kind === 'highpass' ? seq(taps, j => Number(j === r)) : low(upper)
  const h = top.map((v, j) => v - base[j])
  const center = kind === 'highpass' ? 0.5 : (lower + upper) / 2
  const gain = h.reduce((s, v, j) => s + v * Math.cos(2 * Math.PI * center * (j - r)), 0)
  check(gain >= 0.25, 'passband too narrow for taps')
  return h.map(v => v / gain)
}

function convolve(x, h, step = 1) {
  const period = 2 * (x.length - 1), r = (h.length - 1) / 2
  return seq(Math.ceil(x.length / step), i => {
    let y = 0
    for (let j = 0; j < h.length; j++) {
      const k = Math.abs(i * step + j - r) % period
      y += h[j] * x[k < x.length ? k : period - k]
    }
    return y
  })
}

// Stack blocks track each point's minimum back to the nearest strictly taller point.
// Merging equal heights allows plateaus and equal-height neighbors to share a basin.
function sideMin(x, direction) {
  const stack = [], mins = new Array(x.length)
  for (let i = direction > 0 ? 0 : x.length - 1; i >= 0 && i < x.length; i += direction) {
    let m = x[i]
    while (stack.length && x[stack[stack.length - 1]] <= x[i]) {
      m = Math.min(m, mins[stack.pop()])
    }
    mins[i] = m
    stack.push(i)
  }
  return mins
}
function pick(candidates, scores, minDistance) {
  const blocked = new Uint8Array(scores.length), accepted = []
  candidates.sort((a, b) => scores[b] - scores[a] || a - b)
  for (const i of candidates) {
    if (blocked[i]) continue
    accepted.push(i)
    blocked.fill(1, Math.max(0, i - minDistance + 1), i + minDistance)
  }
  accepted.sort((a, b) => a - b)
  return accepted
}
function peaks({ values: x, sampleRate: fs, minProminence, minDistance }) {
  const left = sideMin(x, 1), right = sideMin(x, -1)
  const prominence = i => x[i] - Math.max(left[i], right[i])
  const candidates = []
  for (let i = 1; i < x.length - 1; i++) {
    if (x[i] <= x[i - 1]) continue
    const start = i
    while (x[i + 1] === x[start]) i++
    const mid = Math.floor((start + i) / 2)
    if (x[i + 1] < x[i] && prominence(mid) >= minProminence) candidates.push(mid)
  }
  const accepted = pick(candidates, x, minDistance)
  return { indices: accepted, times: accepted.map(i => i / fs),
    heights: accepted.map(i => x[i]), prominences: accepted.map(prominence) }
}

// Center before taking dot products and scale differences relative to each window.
function pearson(x, y, a, b, k) {
  let sx = 0, sy = 0, ax = 0, ay = 0
  for (let i = 0; i < k; i++) {
    sx += x[a + i] - x[a]
    sy += y[b + i] - y[b]
    ax = Math.max(ax, Math.abs(x[a + i] - x[a]))
    ay = Math.max(ay, Math.abs(y[b + i] - y[b]))
  }
  if (!ax || !ay) return null
  const mx = sx / k, my = sy / k
  let xx = 0, yy = 0, xy = 0
  for (let i = 0; i < k; i++) {
    const u = (x[a + i] - x[a] - mx) / ax, v = (y[b + i] - y[b] - my) / ay
    xx += u * u
    yy += v * v
    xy += u * v
  }
  if (!xx || !yy) return null
  return clamp(xy / Math.sqrt(xx) / Math.sqrt(yy), -1, 1)
}

// Positive lag means a later observation in x.
function delay({ values: x, reference: y, sampleRate: fs, maxLag }) {
  const n = x.length
  check(n === y.length, 'reference length must equal values length')
  check(maxLag <= Math.min(n - 3, n / 2), 'maxLag must leave half the samples and at least three')
  let best
  for (let lag = -maxLag; lag <= maxLag; lag++) {
    const a = Math.max(lag, 0), b = Math.max(-lag, 0), k = n - Math.abs(lag)
    const correlation = pearson(x, y, a, b, k)
    if (correlation === null) continue
    if (!best || correlation > best.correlation + 1e-12 ||
      (Math.abs(correlation - best.correlation) <= 1e-12 && Math.abs(lag) < Math.abs(best.lag))) {
      best = { lag, seconds: lag / fs, correlation, overlap: k }
    }
  }
  check(best, 'no varying overlap available for correlation')
  return best
}

function match({ values: x, reference: y, sampleRate: fs, minCorrelation, minDistance }) {
  check(y.length <= x.length, 'template exceeds signal length')
  check(y.some(v => v !== y[0]), 'template must vary')
  const scores = seq(x.length - y.length + 1, i => {
    const r = pearson(x, y, i, 0, y.length)
    return r === null ? -Infinity : r > 1 - 8 * Number.EPSILON ? 1 : r
  })
  const candidates = []
  for (let i = 0; i < scores.length; i++) {
    const start = i, score = scores[i]
    while (scores[i + 1] === score) i++
    if (score >= minCorrelation && !(scores[start - 1] > score || scores[i + 1] > score)) {
      candidates.push(Math.floor((start + i) / 2))
    }
  }
  const indices = pick(candidates, scores, minDistance)
  return { indices, times: indices.map(i => i / fs), correlations: indices.map(i => scores[i]) }
}

// Dynamic time warping with an index corridor. In row i, slot d = j - i + radius.
// A diagonal predecessor has the same slot, a vertical one the next slot.
// Store only two cost rows plus a byte per visited slot to recover the path.
function warp({ values: x, reference: y, radius }) {
  const n = x.length, m = y.length, width = 2 * radius + 1
  check(Math.abs(n - m) <= radius, 'radius cannot reach the final sample')
  let previous = new Float64Array(width).fill(Infinity), row = new Float64Array(width)
  const links = new Uint8Array(n * width)
  const peak = a => a.reduce((s, v) => Math.max(s, Math.abs(v)), 0)
  const scale = Math.max(peak(x), peak(y)) || 1
  previous[radius] = 0
  for (let i = 0; i < n; i++) {
    row.fill(Infinity)
    for (let j = Math.max(0, i - radius); j <= Math.min(m - 1, i + radius); j++) {
      const d = j - i + radius
      let cost = previous[d], move = 0
      if (d + 1 < width && previous[d + 1] < cost) {
        cost = previous[d + 1]
        move = 1
      }
      if (d > 0 && row[d - 1] < cost) {
        cost = row[d - 1]
        move = 2
      }
      links[i * width + d] = move
      row[d] = cost + square((x[i] - y[j]) / scale)
    }
    const temp = previous
    previous = row
    row = temp
  }
  const values = Array(m).fill(0), mapping = Array(m).fill(0), count = new Uint16Array(m)
  let i = n - 1, j = m - 1, steps = 0
  while (i >= 0 && j >= 0) {
    const move = links[i * width + j - i + radius]
    steps++
    values[j] += x[i]
    mapping[j] += i
    count[j]++
    if (move !== 2) i--
    if (move !== 1) j--
  }
  for (let k = 0; k < m; k++) {
    values[k] /= count[k]
    mapping[k] /= count[k]
  }
  return { values, mapping, steps, rmse: scale * Math.sqrt(previous[m - n + radius] / steps) }
}

export const temporal = [
  {
    id: 'signal.hampel', title: 'Hampel spike repair',
    description: 'Replace outliers using a centered median and MAD scaled by 1.4826. Return corrected samples and changed indices.',
    input: schema({ values: samples(3), radius: int(1, 64), threshold: num(0.1, 100) }),
    output: schema({ values: series, indices }),
    example: { values: [1, 1, 1, 30, 1, 1, 1], radius: 2, threshold: 3 },
    run({ values: x, radius, threshold }) {
      check(2 * radius + 1 <= x.length, 'Hampel window exceeds signal length')
      const indices = []
      const values = x.map((v, i) => {
        const window = x.slice(Math.max(0, i - radius), i + radius + 1)
        const m = median(window)
        const mad = median(window.map(t => Math.abs(t - m)))
        if (Math.abs(v - m) <= threshold * 1.4826 * mad) return v
        indices.push(i)
        return m
      })
      return { values, indices }
    }
  },
  {
    id: 'signal.detrend', title: 'Remove linear baseline',
    description: 'Remove a least-squares trend in sample index. Return residuals, slope per sample and intercept at index zero.',
    input: schema({ values }), output: schema({ values: series, slope: num(), intercept: num() }),
    example: { values: [2, 3, 5, 5, 6] },
    run({ values: x }) {
      const n = x.length, center = (n - 1) / 2
      const meanOffset = x.reduce((s, v) => s + (v - x[0]), 0) / n
      const slope = 12 * x.reduce((s, v, i) => s + (i - center) * (v - x[0]), 0) / (n * (n * n - 1))
      return { values: x.map((v, i) => (v - x[0]) - meanOffset - slope * (i - center)),
        slope, intercept: x[0] + (meanOffset - slope * center) }
    }
  },
  {
    id: 'signal.resample', title: 'Regularize irregular sampling',
    description: 'Interpolate onto a uniform grid from the first timestamp. Refuse gaps longer than maxGap seconds or oversized grids.',
    input: schema({ values, times, sampleRate, maxGap: num(1e-12, 2e12) }),
    output: schema({ values: array(num(), 2), times: array(num(), 2) }),
    example: { values: [1, 2, 7], times: [0, 0.2, 0.7], sampleRate: 10, maxGap: 0.5 },
    run({ values: x, times: ts, sampleRate: fs, maxGap }) {
      checkTimes(x, ts, maxGap)
      const start = ts[0], end = ts[ts.length - 1], span = (end - start) * fs
      const rounding = Math.min(1e-4, 2 * Number.EPSILON * (Math.abs(start) + Math.abs(end)) * fs)
      const n = Math.floor(span + rounding + 8 * Number.EPSILON * span) + 1
      check(n >= 2, 'requested grid must have at least two observations')
      check(n <= LIMIT, 'requested grid exceeds 8192 samples')
      const times = [], values = []
      let k = 1
      for (let j = 0; j < n; j++) {
        const t = Math.min(end, start + j / fs)
        check(!j || t > times[j - 1], 'timestamp precision too low for requested grid')
        check(!j || Math.abs((t - times[j - 1]) * fs - 1) <= .001, 'grid precision too low, subtract start time')
        times.push(t)
        while (ts[k] < t) k++
        const w = (t - ts[k - 1]) / (ts[k] - ts[k - 1])
        values.push((1 - w) * x[k - 1] + w * x[k])
      }
      return { values, times }
    }
  },
  {
    id: 'signal.peaks', title: 'Find prominent peaks',
    description: 'Identify local maxima with topographic prominence and a minimum separation in samples. Resolve plateaus at the earlier midpoint.',
    input: schema({ values: samples(3), sampleRate, minProminence: num(0, 2e50), minDistance: int(1, LIMIT) }),
    output: schema({ indices, times: decimal, heights: decimal, prominences: decimal }),
    example: { values: [0, 4, 2, 3, 3, 0], sampleRate: 10, minProminence: 1, minDistance: 1 },
    run: peaks
  },
  {
    id: 'signal.savgol', title: 'Savitzky–Golay smoothing and derivatives',
    description: 'Fit local quadratic or cubic polynomials. Derivative order 0 smooths, 1 gives units per second, 2 gives units per second squared.',
    input: schema({ values: samples(5), radius: int(2, 64), degree: int(2, 3), derivative: int(0, 2), sampleRate }),
    output: schema({ values: series }),
    example: { values: [0, 1, 4, 9, 16, 25], radius: 2, degree: 2, derivative: 1, sampleRate: 1 },
    run: localPolynomial
  },
  {
    id: 'signal.fir', title: 'Zero-phase FIR filtering',
    description: 'Filter an offline trace with a Blackman-windowed sinc kernel and reflected boundaries. Set upperCutoff in Hz only for bandpass.',
    input: schema({ values, sampleRate, kind: choice('lowpass', 'highpass', 'bandpass'),
      cutoff: sampleRate, upperCutoff: sampleRate, taps: int(7, 255) }, ['values', 'sampleRate', 'kind', 'cutoff', 'taps']),
    output: schema({ values: series, coefficients: array(num(), 7) }),
    example: { values: wave, kind: 'lowpass', sampleRate: 100, cutoff: 15, taps: 9 },
    run({ values: x, kind, sampleRate: fs, cutoff, upperCutoff, taps }) {
      check(taps % 2 === 1, 'taps must be odd')
      check(cutoff < fs / 2, 'cutoff must be below Nyquist')
      if (kind === 'bandpass') {
        check(cutoff < upperCutoff && upperCutoff < fs / 2, 'bandpass requires cutoff < upperCutoff < Nyquist')
      } else check(upperCutoff === undefined, 'upperCutoff is only valid for bandpass')
      const coefficients = design(taps, kind, cutoff / fs, upperCutoff / fs)
      return { values: convolve(x, coefficients), coefficients }
    }
  },
  {
    id: 'signal.notch', title: 'Reject a narrow interference tone',
    description: 'Apply a causal second-order notch at frequency in Hz with specified quality factor. Initialize at the first sample.',
    input: schema({ values, sampleRate, frequency: sampleRate, quality: num(0.1, 1000) }),
    output: schema({ values: series }),
    example: { values: wave, sampleRate: 200, frequency: 50, quality: 5 },
    run({ values: x, sampleRate: fs, frequency, quality }) {
      const f = frequency / fs
      check(f >= 1e-6 && f <= 0.5 - 1e-6, 'frequency must lie safely between DC and Nyquist')
      const angle = 2 * Math.PI * f, a = Math.sin(angle) / (2 * quality), b = -2 * Math.cos(angle)
      let x1 = 0, x2 = 0, y1 = 0, y2 = 0
      return { values: x.map(v => {
        const u = v - x[0], y = (u + b * (x1 - y1) + x2 - (1 - a) * y2) / (1 + a)
        x2 = x1
        x1 = u
        y2 = y1
        y1 = y
        return y + x[0]
      }) }
    }
  },
  {
    id: 'signal.decimate', title: 'Anti-aliased rate reduction',
    description: 'Reduce sample rate by an integer factor using a centered anti-alias low-pass and reflected boundaries. Keep index zero.',
    input: schema({ values, sampleRate, factor: int(2, 16) }),
    output: schema({ values: series, sampleRate: num(0, 1e9) }),
    example: { values: wave, sampleRate: 100, factor: 2 },
    run({ values: x, sampleRate: fs, factor }) {
      check(factor < x.length, 'factor must leave at least two observations')
      return { values: convolve(x, design(24 * factor + 1, 'lowpass', 0.38 / factor), factor),
        sampleRate: fs / factor }
    }
  },
  {
    id: 'signal.events', title: 'Hysteresis event intervals',
    description: 'Start on values at or above high, end at or below low. Return zero-based starts, exclusive ends and maxima for sustained events.',
    input: schema({ values, high: num(-1e50, 1e50), low: num(-1e50, 1e50), minSamples: int(1, LIMIT) }),
    output: schema({ starts: indices, ends: array(int(1, LIMIT)), maxima: decimal }),
    example: { values: [0, 4, 3, 2, 1, 0, 4, 4], high: 4, low: 1, minSamples: 2 },
    run({ values: x, high, low, minSamples }) {
      check(high > low, 'high must exceed low')
      const starts = [], ends = [], maxima = []
      for (let i = 0; i < x.length; i++) {
        if (x[i] < high) continue
        const start = i
        let peak = x[i]
        while (i < x.length && x[i] > low) peak = Math.max(peak, x[i++])
        if (i - start >= minSamples) {
          starts.push(start)
          ends.push(i)
          maxima.push(peak)
        }
      }
      return { starts, ends, maxima }
    }
  },
  {
    id: 'signal.delay', title: 'Estimate inter-sensor lag',
    description: 'Maximize overlap Pearson correlation over integer lags. A positive lag means values trails reference. Reject flat traces.',
    input: schema({ values: samples(4), reference: samples(4), sampleRate, maxLag: int(1, 1024) }),
    output: schema({ lag: int(-1024, 1024), seconds: num(), correlation: num(-1, 1), overlap: int(3, LIMIT) }),
    example: { values: [0, 0, 1, 4, -2, 1, 2], reference: [0, 1, 4, -2, 1, 2, 0], sampleRate: 20, maxLag: 2 },
    run: delay
  },
  {
    id: 'signal.rms', title: 'Rolling RMS envelope',
    description: 'Measure local root-mean-square amplitude over a trailing sample window. Warm up using the observations available.',
    input: schema({ values, window: int(1, 512) }),
    output: schema({ values: series }),
    example: { values: [3, -4, 0, 5], window: 2 },
    run({ values: x, window }) {
      check(window <= x.length, 'window exceeds signal length')
      // Recompute bounded windows to avoid retaining cancellation errors after large peaks.
      return { values: seq(x.length, i => {
        let scale = 0, sum = 0
        const start = Math.max(0, i + 1 - window)
        for (let j = start; j <= i; j++) {
          const v = Math.abs(x[j])
          if (v > scale) {
            sum = 1 + sum * square(scale / v)
            scale = v
          } else if (v > 0) sum += square(v / scale)
        }
        return scale * Math.sqrt(sum / (i - start + 1))
      }) }
    }
  },
  {
    id: 'signal.crossings', title: 'Interpolate level crossings',
    description: 'Locate true threshold crossings to sub-sample precision. Ignore tangencies and time flat runs at their midpoint. Return +1 rising and -1 falling.',
    input: schema({ values, sampleRate, level: num(-1e50, 1e50) }),
    output: schema({ times: decimal, directions: array(int(-1, 1)) }),
    example: { values: [-1, 1, 2, 0, 0, -1], sampleRate: 2, level: 0 },
    run({ values: x, level, sampleRate: fs }) {
      let previous = -1
      const times = [], directions = []
      for (let i = 0; i < x.length; i++) {
        if (x[i] === level) continue
        if (previous >= 0 && (x[previous] < level) !== (x[i] < level)) {
          const q = i - previous === 1
            ? previous + (level - x[previous]) / (x[i] - x[previous]) : (previous + i) / 2
          times.push(q / fs)
          directions.push(x[i] > level ? 1 : -1)
        }
        previous = i
      }
      return { times, directions }
    }
  },
  {
    id: 'signal.integrate', title: 'Integrate irregular samples',
    description: 'Compute signed cumulative trapezoidal area and total absolute area. Split line segments at zero crossings before taking magnitudes.',
    input: schema({ values, times }),
    output: schema({ values: series, area: num(), absoluteArea: num(0) }),
    example: { values: [1, -1, 2], times: [0, 1, 3] },
    run({ values: x, times: ts }) {
      checkTimes(x, ts)
      const values = [0]
      let area = 0, absoluteArea = 0
      for (let i = 1; i < x.length; i++) {
        const a = x[i - 1], b = x[i], dt = ts[i] - ts[i - 1]
        area += dt * (a + b) / 2
        values.push(area)
        if ((a < 0 && b > 0) || (b < 0 && a > 0)) {
          const t = Math.abs(a) / (Math.abs(a) + Math.abs(b))
          absoluteArea += dt * (t * Math.abs(a) + (1 - t) * Math.abs(b)) / 2
        } else absoluteArea += dt * Math.abs(a + b) / 2
      }
      return { values, area, absoluteArea }
    }
  },
  {
    id: 'signal.calibrate', title: 'Calibrate a linear sensor',
    description: 'Fit a paired affine calibration to reference observations. Return calibrated values, gain, offset and in-sample root mean square error.',
    input: schema({ values, reference: samples() }),
    output: schema({ values: series, gain: num(), offset: num(), rmse: num(0) }),
    example: { values: [1, 3, 5, 7], reference: [7, 11, 15, 19] },
    run({ values: x, reference: y }) {
      check(x.length === y.length, 'reference and values must have equal length')
      const meanOffset = a => a.reduce((s, v) => s + (v - a[0]), 0) / a.length
      const mx = meanOffset(x), my = meanOffset(y)
      const scale = a => a.reduce((s, v) => Math.max(s, Math.abs(v - a[0])), 0)
      const ax = scale(x), ay = scale(y) || 1
      check(ax > 0, 'calibration requires measurable variation')
      let sx = 0, sxy = 0
      for (let i = 0; i < x.length; i++) {
        const dx = (x[i] - x[0] - mx) / ax
        sx += dx * dx
        sxy += dx * ((y[i] - y[0] - my) / ay)
      }
      check(sx > 0, 'calibration requires measurable variation')
      const gain = sxy / sx * ay / ax
      check(Math.abs(gain) <= 1e300 && (gain !== 0 || sxy === 0), 'calibration gain exceeds numerical range')
      const offset = y[0] + my - gain * (x[0] + mx)
      const values = x.map(v => y[0] + (my + gain * (v - x[0] - mx)))
      const rmse = Math.hypot(...values.map((v, i) => v - y[i])) / Math.sqrt(x.length)
      return { values, gain, offset, rmse }
    }
  },
  {
    id: 'signal.match', title: 'Detect a waveform template',
    description: 'Find local maxima of sliding normalized cross-correlation against a reference waveform. Return match starts separated by minDistance samples.',
    input: schema({ values: samples(3), reference: { ...samples(3), maxItems: 1024 }, sampleRate,
      minCorrelation: num(0, 1), minDistance: int(1, LIMIT) }),
    output: schema({ indices, times: decimal, correlations: array(num(0, 1)) }),
    example: { values: [1, 3, 1, 0, 0, 2, 9, 2], reference: [0, 1, 0], sampleRate: 10, minCorrelation: 0.99, minDistance: 3 },
    run: match
  },
  {
    id: 'signal.warp', title: 'Dynamic time warping',
    description: 'Align a full trace to a reference within a sample radius. Return averaged values and input indices for each reference index plus path length and path RMSE.',
    input: schema({ values, reference: samples(), radius: int(0, 128) }),
    output: schema({ values: series, mapping: array(num(0, LIMIT - 1), 2), steps: int(2, 2 * LIMIT - 1), rmse: num(0) }),
    example: { values: [0, 1, 1, 2, 3], reference: [0, 1, 2, 3], radius: 1 },
    run: warp
  }
]
