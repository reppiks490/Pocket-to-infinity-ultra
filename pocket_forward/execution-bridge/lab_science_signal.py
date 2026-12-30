"""Finite-record signal analysis. Frequency bins use cycles per record unless Hz is specified."""

from cmath import rect
from math import cos, exp, fsum, hypot, log10, pi, sin, sqrt, tau
from statistics import fmean

from lab_core import require, tool


def _dft(values, inverse=False):
    n = len(values)
    sign = 1 if inverse else -1
    roots = [rect(1, sign*tau*i/n) for i in range(n)]
    return [sum(x*roots[(k*j) % n] for j, x in enumerate(values))/(n if inverse else 1) for k in range(n)]


@tool("signal.analytic", "Discrete Hilbert transform and analytic envelope of a real periodic record.",
      {"values": [1, 0, -1, 0]}, {"hilbert": [0, 1, 0, -1], "envelope": [1, 1, 1, 1]})
def analytic(values: list[float]):
    n = len(values)
    require(3 <= n <= 512, "Use 3 to 512 periodic samples")
    bins = _dft(values)
    for k in range(1, n):
        if 2*k < n:
            bins[k] *= 2
        elif 2*k > n:
            bins[k] = 0
    z = _dft(bins, inverse=True)
    return dict(hilbert=[v.imag for v in z], envelope=[abs(v) for v in z])


@tool("signal.spectral_derivative", "Fourier differentiation of a periodic sample record without a repeated endpoint.",
      {"values": [0, 1, 0, -1], "sample_hz": 4},
      {"per_second": [6.283185307179586, 0, -6.283185307179586, 0]})
def spectral_derivative(values: list[float], sample_hz: float):
    n = len(values)
    require(n >= 3 and sample_hz > 0, "Use positive sample rate and at least three samples")
    bins = _dft(values)
    for k in range(n):
        mode = 0 if 2*k == n else (k if 2*k < n else k-n)
        bins[k] *= 1j*tau*sample_hz*mode/n
    return dict(per_second=[x.real for x in _dft(bins, inverse=True)])


@tool("signal.harmonic_distortion", "Total harmonic distortion of a coherent periodic record from integer fundamental cycles.",
      {"values": [1.2, -0.2, -0.8, -0.2, 1.2, -0.2, -0.8, -0.2], "cycles": 2},
      {"fundamental_rms": 0.7071067811865476, "thd": 0.282842712474619})
def harmonic_distortion(values: list[float], cycles: int):
    n = len(values)
    require(1 <= cycles <= n//4, "Need a fundamental and at least one harmonic within Nyquist")
    bins = _dft(values)
    rms = [abs(bins[k])/n*(1 if 2*k == n else sqrt(2)) for k in range(cycles, n//2+1, cycles)]
    require(rms[0] > 1e-12*max(map(abs, values)), "Fundamental absent or too weak")
    return dict(fundamental_rms=rms[0], harmonic_rms=rms[1:], thd=hypot(*rms[1:])/rms[0])


@tool("signal.time_delay_phase", "Estimate group delay from a straight line fit of unwrapped phase radians versus frequency Hz.",
      {"frequency_hz": [0, 10, 20], "phase_rad": [0, -1, -2]},
      {"delay_seconds": 0.015915494309189534, "phase_offset": 0})
def time_delay_phase(frequency_hz: list[float], phase_rad: list[float]):
    require(len(frequency_hz) == len(phase_rad) >= 2 and min(frequency_hz) >= 0
            and all(a < b for a, b in zip(frequency_hz, frequency_hz[1:])),
            "Require increasing nonnegative frequencies and one unwrapped phase for each")
    x, y = fmean(frequency_hz), fmean(phase_rad)
    slope = fsum((f-x)*(p-y) for f, p in zip(frequency_hz, phase_rad))/fsum((f-x)**2 for f in frequency_hz)
    residuals = [p-y-slope*(f-x) for f, p in zip(frequency_hz, phase_rad)]
    return dict(delay_seconds=-slope/tau, phase_offset=y-slope*x, rms_phase=hypot(*residuals)/sqrt(len(residuals)))


@tool("signal.schmitt_trigger", "Recover binary levels and switch indices from a noisy trace using hysteresis thresholds.",
      {"values": [1, 3, 2, 1, -1, 1, 4], "low": 0, "high": 3},
      {"levels": [0, 1, 1, 1, 0, 0, 1], "edges": [1, 4, 6]})
def schmitt_trigger(values: list[float], low: float, high: float, initial: bool = False):
    require(values and low < high, "Use low < high and at least one sample")
    state = int(initial)
    levels, edges = [], []
    for i, x in enumerate(values):
        if (state and x <= low) or (not state and x >= high):
            edges.append(i)
            state = 1-state
        levels.append(state)
    return dict(levels=levels, edges=edges)


@tool("signal.cycle_jitter", "Interpolate rising threshold crossings and measure period jitter in seconds.",
      {"values": [-1, 1, -1, 1, -1, -1, 1], "sample_hz": 10},
      {"crossings": [0.05, 0.25, 0.55], "period_seconds": 0.25, "jitter_rms": 0.05})
def cycle_jitter(values: list[float], sample_hz: float, threshold: float = 0):
    require(sample_hz > 0, "Positive sampling frequency required")
    times = [(i+(threshold-a)/(b-a))/sample_hz for i, (a, b) in enumerate(zip(values, values[1:]))
             if a < threshold <= b]
    require(len(times) >= 3, "Trace must include at least three rising crossings")
    spans = [b-a for a, b in zip(times, times[1:])]
    avg = fmean(spans)
    return dict(crossings=times, period_seconds=avg, jitter_rms=sqrt(fmean((v-avg)**2 for v in spans)),
                jitter_peak_to_peak=max(spans)-min(spans))


@tool("signal.adc_quantize", "Simulate a uniform mid-rise analog to digital converter and reconstruct bin midpoints.",
      {"volts": [-1, 0, 1.1, 3.9, 4.1], "low": 0, "high": 4, "bits": 2},
      {"codes": [0, 0, 1, 3, 3], "clipped": 2, "step": 1})
def adc_quantize(volts: list[float], low: float, high: float, bits: int):
    require(volts and high > low and 1 <= bits <= 32, "Use ordered voltage limits and 1 to 32 bits")
    levels = 1 << bits
    step = (high-low)/levels
    codes = [min(levels-1, max(0, int((v-low)/step))) for v in volts]
    recon = [low+(c+0.5)*step for c in codes]
    return dict(codes=codes, step=step, reconstructed=recon, clipped=sum(v < low or v > high for v in volts),
                rms_error=sqrt(fmean((r-v)**2 for r, v in zip(recon, volts))))


@tool("signal.window_calibration", "Compute coherent gain, equivalent noise bandwidth in bins and scalloping loss of a spectral window.",
      {"window": [0, 1, 1, 0]}, {"coherent_gain": 0.5, "enbw": 2})
def window_calibration(window: list[float]):
    n, total = len(window), fsum(window)
    require(n >= 2 and min(window) >= 0 and total > 0, "Use at least two nonnegative weights with positive sum")
    half_bin = abs(sum(rect(v, pi*i/n) for i, v in enumerate(window)))
    return dict(coherent_gain=total/n, enbw=n*fsum(v*v for v in window)/total**2,
                scalloping_loss_db=20*log10(total/half_bin))


@tool("signal.notch_design", "Design a unity-passband digital biquad notch using center frequency in Hz and quality factor.",
      {"sample_hz": 1000, "center_hz": 250, "quality": 2},
      {"numerator": [0.8, 0, 0.8], "denominator": [1, 0, 0.6]})
def notch_design(sample_hz: float, center_hz: float, quality: float):
    require(0 < center_hz < sample_hz/2 and quality > 0, "Center must be inside Nyquist with positive Q")
    omega = tau*center_hz/sample_hz
    alpha = sin(omega)/(2*quality)
    b0, b1 = 1/(1+alpha), -2*cos(omega)/(1+alpha)
    return dict(numerator=[b0, b1, b0], denominator=[1, b1, (1-alpha)*b0])


@tool("signal.stereo_field", "Analyze left and right channel phase correlation, mid-side energy and mono fold-down.",
      {"left": [1, -1, 1], "right": [-1, 1, -1]},
      {"correlation": -1, "mono": [0, 0, 0], "side_fraction": 1})
def stereo_field(left: list[float], right: list[float]):
    require(len(left) == len(right) > 0, "Match left and right samples")
    mid = [(l+r)/2 for l, r in zip(left, right)]
    side = [(l-r)/2 for l, r in zip(left, right)]
    mid_power, side_power = fmean(x*x for x in mid), fmean(x*x for x in side)
    scale = hypot(*left)*hypot(*right)
    corr = fsum(l*r for l, r in zip(left, right))/scale if scale else None
    return dict(correlation=corr, mono=mid, side_fraction=side_power/(side_power+mid_power) if any(mid+side) else None)


@tool("signal.compressor", "Static hard-knee dynamic range compressor curve with makeup gain for input levels in dB.",
      {"levels_db": [-30, -12, -6, 0], "threshold_db": -12, "ratio": 3, "makeup_db": 2},
      {"output_db": [-28, -10, -8, -6], "reduction_db": [0, 0, 4, 8]})
def compressor(levels_db: list[float], threshold_db: float, ratio: float, makeup_db: float = 0):
    require(levels_db and ratio >= 1, "Supply levels and a compression ratio of at least one")
    gain = [max(0, x-threshold_db)*(1-1/ratio) for x in levels_db]
    return dict(reduction_db=gain, output_db=[x-g+makeup_db for x, g in zip(levels_db, gain)])


@tool("signal.envelope_follower", "Smooth rectified samples using separate attack and release time constants in seconds.",
      {"values": [1, 1, 0], "sample_hz": 1, "attack": 1.4426950408889634, "release": 1.4426950408889634},
      {"envelope": [0.5, 0.75, 0.375]})
def envelope_follower(values: list[float], sample_hz: float, attack: float, release: float):
    require(values and min(sample_hz, attack, release) > 0, "Supply samples, positive rate and positive time constants")
    rise, fall = exp(-1/(sample_hz*attack)), exp(-1/(sample_hz*release))
    y, result = 0, []
    for x in map(abs, values):
        a = rise if x > y else fall
        y = a*y+(1-a)*x
        result.append(y)
    return dict(envelope=result)


@tool("signal.zero_order_hold", "Convert irregular timestamped updates to a uniform sample grid using the most recent value.",
      {"times": [0, 0.9, 2.01], "values": [2, 4, 3], "sample_hz": 1, "count": 4},
      {"values": [2, 4, 4, 3]})
def zero_order_hold(times: list[float], values: list[float], sample_hz: float, count: int):
    require(len(times) == len(values) > 0 and all(a < b for a, b in zip(times, times[1:]))
            and sample_hz > 0 and 1 <= count <= 512, "Use increasing time stamps, matched values and 1 to 512 samples")
    grid = [times[0]+i/sample_hz for i in range(count)]
    k = 0
    result = []
    for t in grid:
        while k+1 < len(times) and times[k+1] <= t:
            k += 1
        result.append(values[k])
    return dict(times=grid, values=result)
