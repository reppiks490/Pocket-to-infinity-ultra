"""Optional numerical cross-checks through the actual JSON CLI. Synthetic data only."""

import json
import os
from pathlib import Path
import shutil
import subprocess

import numpy as np
import scipy
from scipy import integrate, interpolate, ndimage, signal, stats
from scipy.sparse import coo_matrix, csgraph

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")
if not NODE:
    raise RuntimeError("Requires a local Node runtime")
ENV = {"PATH": os.path.dirname(NODE), "LANG": "C.UTF-8"}
RTOL, ATOL = 1e-8, 2e-10
calls = []
counts = {}


def run(tool, **args):
    """Start a new CLI and worker for each invocation. Never read site or user data."""
    raw = json.dumps(args, default=lambda x: x.tolist(), allow_nan=False)
    proc = subprocess.run(
        [NODE, "pocket-signal.mjs", "run", tool], cwd=ROOT, input=raw, text=True,
        capture_output=True, env=ENV, timeout=20,
    )
    if proc.returncode:
        raise RuntimeError(f"{tool} CLI failed with status {proc.returncode}")
    reply = json.loads(proc.stdout)
    if reply["receipt"]["id"] != tool:
        raise ValueError("Wrong receipt ID")
    calls.append(tool)
    return reply["result"]


def compare(observed, expected):
    tool = calls[-1]
    actual, reference = np.asarray(observed), np.asarray(expected)
    if actual.shape != reference.shape or not actual.size:
        raise ValueError(f"{tool} returned shape {actual.shape}, expected {reference.shape}")
    if not (np.all(np.isfinite(actual)) and np.all(np.isfinite(reference))):
        raise ValueError(f"{tool} produced nonfinite values")
    if reference.dtype.kind in "iub":
        np.testing.assert_array_equal(actual, reference, err_msg=tool)
    else:
        np.testing.assert_allclose(actual, reference, atol=ATOL, rtol=RTOL, err_msg=tool)
    counts[tool] = counts.get(tool, 0) + actual.size


def check_sensors(x, times, rate):
    row = run("sensor.clock", times=times)
    intervals = np.diff(times)
    jitter = intervals / intervals.mean() - 1
    compare([row["medianStep"], row["maxRelativeJitter"], row["rmsRelativeJitter"]],
            [np.median(intervals), np.abs(jitter).max(), np.sqrt(np.mean(jitter**2))])
    row = run("sensor.levels", values=x)
    compare([row["mean"], row["rms"], row["acRms"], row["peakToPeak"]],
            [x.mean(), np.sqrt(np.mean(x*x)), x.std(), np.ptp(x)])
    compare([row["p05"], row["median"], row["p95"]], np.percentile(x, [5, 50, 95]))
    axes = np.column_stack((x, np.roll(x, 15), x*x))
    row = run("sensor.triaxial", x=x, y=axes[:, 1], z=axes[:, 2])
    compare(row["values"], np.linalg.norm(axes, axis=1))
    compare(row["dynamicRms"], np.linalg.norm(axes.std(axis=0)))

    segments = run("sensor.allan", values=x, sampleRate=rate)["levels"]
    for k, segment in enumerate(segments):
        m = 2**k
        moving = np.lib.stride_tricks.sliding_window_view(x, m).mean(axis=1)
        compare(segment["deviation"], np.sqrt(np.mean((moving[m:] - moving[:-m])**2) / 2))
    # Augment the knots where the piecewise linear interpolant crosses zero.
    curve = interpolate.make_interp_spline(times, x, k=1)
    roots = interpolate.PPoly.from_spline(curve).roots(extrapolate=False)
    knots = np.unique(np.r_[times, roots])
    plus = integrate.trapezoid(np.maximum(curve(knots), 0), knots)
    minus = integrate.trapezoid(np.maximum(-curve(knots), 0), knots)
    row = run("sensor.energy", values=x, times=times, maxGap=1)
    compare(3600 * np.array([row["deliveredWh"], row["returnedWh"], row["netWh"]]),
            [plus, minus, plus - minus])
    row = run("signal.integrate", values=x, times=times)
    compare(row["values"], integrate.cumulative_trapezoid(x, times, initial=0))
    compare(row["absoluteArea"], plus + minus)
    row = run("signal.resample", values=x, times=times, maxGap=1, sampleRate=rate)
    grid = np.arange(len(x)) / rate
    compare(row["times"], grid)
    compare(row["values"], curve(grid))


def check_time(x, y, rate):
    args = dict(values=x, sampleRate=rate)
    row = run("signal.calibrate", values=x, reference=y)
    fit = stats.linregress(x, y)
    compare([row["gain"], row["offset"]], [fit.slope, fit.intercept])
    compare(row["values"], x * fit.slope + fit.intercept)
    compare(run("signal.detrend", values=x)["values"], signal.detrend(x))
    for derivative in range(3):
        row = run("signal.savgol", **args, degree=3, radius=8, derivative=derivative)
        compare(row["values"], signal.savgol_filter(x, 17, 3, deriv=derivative, delta=1/rate))
    row = run("signal.fir", **args, taps=61, kind="lowpass", cutoff=19)
    h = signal.firwin(61, 19, fs=rate, window="blackman")
    compare(row["coefficients"], h)
    compare(row["values"], ndimage.convolve1d(x, h, mode="mirror"))
    row = run("signal.decimate", **args, factor=4)
    h = signal.firwin(97, 0.38 * rate/4, fs=rate, window="blackman")
    compare(row["values"], ndimage.convolve1d(x, h, mode="mirror")[::4])
    compare(row["sampleRate"], rate/4)

    row = run("signal.rms", values=x, window=23)
    weight = np.ones(23)
    energy = np.convolve(x*x, weight)[:len(x)]
    compare(row["values"], np.sqrt(energy / np.minimum(np.arange(1, len(x)+1), 23)))
    row = run("signal.peaks", **args, minProminence=.15, minDistance=1)
    idx, props = signal.find_peaks(x, prominence=.15)
    compare(row["indices"], idx)
    compare(row["prominences"], props["prominences"])
    row = run("signal.delay", **args, reference=y, maxLag=20)
    lags = np.arange(-20, 21)
    corr = [stats.pearsonr(x[max(0, d):len(x)+min(0, d)],
                           y[max(0, -d):len(y)-max(0, d)]).statistic for d in lags]
    compare(row["lag"], lags[np.argmax(corr)])
    compare(row["correlation"], max(corr))
    template = x[48:79]
    row = run("signal.match", **args, reference=template, minCorrelation=.7, minDistance=1)
    windows = np.lib.stride_tricks.sliding_window_view(x, len(template))
    scores = stats.pearsonr(windows, template[None, :], axis=1).statistic
    idx = signal.find_peaks(np.r_[-np.inf, scores, -np.inf], height=.7)[0] - 1
    compare(row["indices"], idx)
    compare(row["correlations"], scores[idx])


def check_frequency(x, y, times, rate):
    args = dict(values=x, sampleRate=rate)
    for window, samples in (("hann", x), ("hamming", x[:-1]), ("blackman", x[:256])):
        row = run("spectrum.psd", values=samples, sampleRate=rate, window=window)
        freq, density = signal.periodogram(samples, rate, window)
        compare(row["frequencies"], freq)
        compare(row["density"], density)
        compare(row["power"], density.sum() * freq[1])

    frames = dict(**args, frameSize=95, hopSize=27)
    kwargs = dict(fs=rate, window="hann", nperseg=95, noverlap=68)
    freq, power = signal.welch(x, **kwargs)
    row = run("spectrum.welch", **frames)
    compare(row["frequencies"], freq)
    compare(row["density"], power)
    freq, centers, image = signal.spectrogram(x, **kwargs)
    row = run("spectrum.spectrogram", **frames)
    compare(row["frequencies"], freq)
    # The lab reports the midpoint of sample indices. SciPy uses frame edges.
    compare(row["times"], centers - .5/rate)
    compare(row["density"], image.T)
    row = run("spectrum.coherence", **frames, reference=y)
    compare(row["coherence"], signal.coherence(y, x, **kwargs)[1])
    transfer = signal.csd(y, x, **kwargs)[1] / signal.welch(y, **kwargs)[1]
    compare(row["gain"], np.abs(transfer))
    compare(np.exp(1j * np.array(row["phase"])), transfer / np.abs(transfer))

    row = run("spectrum.analytic", **args)
    analytic = signal.hilbert(x)
    compare(row["quadrature"], analytic.imag)
    compare(row["envelope"], np.abs(analytic))
    compare(row["frequency"], np.angle(analytic[1:] / analytic[:-1]) * rate/(2*np.pi))
    row = run("spectrum.cepstrum", **args)
    compare(row["cepstrum"], np.fft.ifft(np.log(np.abs(np.fft.fft(x)))).real[:len(x)//2+1])
    row = run("spectrum.lomb_scargle", values=x, times=times, minFrequency=1, maxFrequency=45, steps=257)
    trials = np.linspace(1, 45, 257)
    power = signal.lombscargle(times, x, 2*np.pi*trials, normalize=True, floating_mean=True)
    compare(row["power"], power)
    compare(row["frequency"], trials[power.argmax()])

    row = run("spectrum.harmonics", **args, fundamental=7.5, count=4)
    phase = 2*np.pi*7.5*np.arange(len(x))[:, None]/rate * np.arange(1, 5)
    design = np.column_stack((np.ones(len(x)), np.cos(phase), np.sin(phase)))
    coeff = np.linalg.lstsq(design, x, rcond=None)[0]
    compare(row["amplitudes"], np.hypot(coeff[1:5], coeff[5:]))
    compare(row["phases"], np.arctan2(-coeff[5:], coeff[1:5]))
    compare(row["residualRms"], np.sqrt(np.mean((x - design @ coeff)**2)))


def intervals(mask):
    labels, _ = ndimage.label(mask)
    return [(obj[0].start, obj[0].stop) for obj in ndimage.find_objects(labels)]


def check_discrete(x, rate):
    row = run("sensor.clipping", values=x, low=-.5, high=.95, minRun=2)
    rails = sorted((a, b) for mask in (x <= -.5, x >= .95) for a, b in intervals(mask) if b-a >= 2)
    compare([(r["start"], r["endExclusive"]) for r in row["runs"]], rails)
    # Sum all suffixes since the last alarm. This does not use an incremental CUSUM.
    row = run("sensor.cusum", values=x, baseline=.25, scale=.4, allowance=.2, limit=7)
    alarm, start = [], 0
    for stop in range(1, len(x)+1):
        suffix = np.cumsum((x[start:stop][::-1]-.25)/.4)
        penalty = np.arange(1, len(suffix)+1)*.2
        top, bottom = np.max(suffix-penalty), np.min(suffix+penalty)
        if top >= 7 or bottom <= -7:
            alarm.append((stop-1, top if top >= 7 else bottom))
            start = stop
    compare([(c["index"], c["score"]) for c in row["crossings"]], alarm)
    # Three closed inner cycles, bounded by the outbound and returning 20-unit swing.
    row = run("sensor.rainflow", values=[0, 20, 2, 15, 5, 13, 7, 10, 0])
    compare(sorted((p["range"], p["count"], p["mean"]) for p in row["cycles"]),
            [(3, 1, 8.5), (8, 1, 9), (13, 1, 8.5), (20, .5, 10), (20, .5, 10)])

    row = run("signal.crossings", values=x, sampleRate=rate, level=.1)
    level = interpolate.make_interp_spline(np.arange(len(x))/rate, x-.1, k=1)
    compare(row["times"], interpolate.PPoly.from_spline(level).roots(extrapolate=False))
    pos = np.arange(len(x))
    rise = np.maximum.accumulate(np.where(x >= 1, pos, -1))
    fall = np.maximum.accumulate(np.where(x <= 0, pos, -1))
    row = run("signal.events", values=x, high=1, low=0, minSamples=3)
    compare(list(zip(row["starts"], row["ends"])), [(a,b) for a,b in intervals(rise > fall) if b-a>=3])
    spiky = x.copy()
    spiky[::47] += 8
    row = run("signal.hampel", values=spiky, radius=4, threshold=3)
    windows = np.lib.stride_tricks.sliding_window_view(np.pad(spiky, 4, constant_values=np.nan), 9)
    medians = np.nanmedian(windows, axis=1)
    mad = stats.median_abs_deviation(windows, axis=1, nan_policy="omit")
    mask = np.abs(spiky-medians) > 3 * 1.4826 * mad
    compare(row["indices"], np.flatnonzero(mask))
    compare(row["values"], np.where(mask, medians, spiky))


def check_alignment(x, y, rate):
    # Convert the digital biquad's quality convention to SciPy's half-power bandwidth.
    w = 2*np.pi*15/rate
    q = w / (2*np.arctan(np.sin(w)/(2*8)))
    b, a = signal.iirnotch(15, q, fs=rate)
    filtered, _ = signal.lfilter(b, a, x, zi=signal.lfilter_zi(b, a)*x[0])
    row = run("signal.notch", values=x, sampleRate=rate, frequency=15, quality=8)
    compare(row["values"], filtered)
    # Solve a small, asymmetric warping problem as a shortest path on a directed grid.
    n, m, radius = 37, 42, 7
    row = run("signal.warp", values=x[:n], reference=y[:m], radius=radius)
    cost = (x[:n, None] - y[None, :m])**2
    edges = [(i*m+j, r*m+c, cost[r,c]) for i in range(n) for j in range(m)
             for r, c in ((i+1,j), (i,j+1), (i+1,j+1)) if r<n and c<m and abs(r-c)<=radius]
    src, dest, weights = zip(*edges)
    graph = coo_matrix((weights, (src, dest)), shape=(n*m, n*m)).tocsr()
    dist, previous = csgraph.dijkstra(graph, indices=0, return_predecessors=True)
    path = [n*m-1]
    while path[-1]:
        path.append(previous[path[-1]])
    compare(row["steps"], len(path))
    compare(row["rmse"], np.sqrt((dist[-1]+cost[0,0])/len(path)))
    compare(row["mapping"], [np.mean([p//m for p in path if p%m==j]) for j in range(m)])


def check_components(x, rate):
    args = dict(values=x, sampleRate=rate)
    freq, density = signal.periodogram(x, rate, "hann")
    row = run("spectrum.features", **args)
    compare(row["centroid"], np.average(freq, weights=density))
    compare(row["entropy"], stats.entropy(density) / np.log(len(density)))
    compare(row["flatness"], stats.gmean(density) / density.mean())
    row = run("spectrum.peaks", **args, count=2)
    idx = signal.find_peaks(density)[0]
    compare([p["bin"] for p in row["peaks"]], idx[np.argsort(density[idx])[-2:][::-1]])
    bands = [0, (freq[44]+freq[45])/2, rate/2]
    row = run("spectrum.bands", **args, bands=[bands[:2], bands[1:]])
    compare(row["powers"], np.histogram(freq, bins=bands, weights=density*freq[1])[0])
    repeated = np.tile(x[:29], 11)
    corr = signal.correlate(repeated, repeated, mode="full")[len(repeated):]
    row = run("spectrum.pitch", values=repeated, sampleRate=rate)
    compare(row["periodSamples"], float(1+corr.argmax()))

    pulses = np.array([0, .47, .95, 1.48, 2.04, 2.51, 2.94, 3.5, 3.93])
    row = run("spectrum.order_tracking", **args, pulseTimes=pulses, samplesPerTurn=32)
    angular_times = np.interp(np.arange((len(pulses)-1)*32)/32, np.arange(len(pulses)), pulses)
    angular = np.interp(angular_times, np.arange(len(x))/rate, x)
    compare(row["synchronous"], angular.reshape(-1,32).mean(axis=0))
    compare(row["density"], signal.periodogram(angular, 32, "hann")[1])

    # Independent wavelet oracle via local Gaussian-weighted sinusoidal regressions.
    trials = [7.5, 16, 32]
    row = run("spectrum.wavelet", **args, frequencies=trials, cycles=6, hopSize=11)
    centers = np.arange(0,len(x),11)
    for j, f in enumerate(trials):
        rad = int(np.ceil(4*6*rate/(2*np.pi*f)))
        centers_ok = (centers >= rad) & (centers+rad < len(x))
        compare(row["valid"][j], centers_ok)
        lags = np.arange(-rad,rad+1)
        phase = 2*np.pi*f/rate*lags
        weights = np.exp(-.25*(phase/6)**2)
        design = np.column_stack((np.ones(len(lags)), np.cos(phase), np.sin(phase)))
        samples = x[centers[centers_ok,None]+lags]
        coeff = np.linalg.lstsq(weights[:,None]*design, weights[:,None]*samples.T, rcond=None)[0]
        compare(np.array(row["amplitude"][j])[centers_ok], np.hypot(coeff[1], coeff[2]))
        compare(np.array(row["phase"][j])[centers_ok], np.arctan2(-coeff[2], coeff[1]))


def check_report(x, rate):
    # Keep a non-numeric quoted field to exercise column selection.
    rows = ['"sensor, id",t,x'] + [f'"A,1",{i/rate},{v}' for i, v in enumerate(x)]
    src = dict(csv="\r\n".join(rows), channel=2, timeColumn=1, header=True, separator="comma")
    compare(run("sensor.read", **src)["values"], x)
    row = run("lab.report", source=src)
    compare(row["clock"]["sampleRate"], float(rate))
    compare(row["levels"]["acRms"], x.std())
    freq, power = signal.periodogram(x, rate, "hann")
    compare(row["psd"]["density"], power)
    compare(row["peaks"][0]["bin"], power.argmax())
    _, _, density = signal.spectrogram(x, rate, window="hann", nperseg=64, noverlap=48)
    compare(row["map"]["density"], density.T)


if __name__ == "__main__":
    rng = np.random.default_rng(113)
    n, fs = 509, 128
    t = np.arange(n) / fs
    irregular = t.copy()
    irregular[1:-1] += rng.uniform(-.3, .3, n-2) / fs
    trace = .25 + np.cos(15*np.pi*t) + .22*np.sin(45*np.pi*t) + .14*rng.normal(size=n)
    response = 1.4 * np.roll(trace, 3) + .38*rng.normal(size=n)
    check_discrete(trace, fs)
    check_alignment(trace, response, fs)
    check_components(trace, fs)
    check_sensors(trace, irregular, fs)
    check_time(trace, response, fs)
    check_frequency(trace, response, irregular, fs)
    check_report(trace, fs)
    listing = subprocess.run(
        [NODE, "pocket-signal.mjs", "list"], capture_output=True, text=True, cwd=ROOT,
        env=ENV, timeout=20, check=True,
    )
    ids = [d["id"] for d in json.loads(listing.stdout)]
    if sorted(counts) != sorted(ids):
        raise ValueError("Reference coverage differs from the CLI inventory")
    print(json.dumps(dict(
        suite="reference", numpy=np.__version__, scipy=scipy.__version__,
        cliCalls=len(calls), ids=len(counts), scalarChecks=sum(counts.values()),
        byTool=counts, rtol=RTOL, atol=ATOL,
    ), sort_keys=True))
