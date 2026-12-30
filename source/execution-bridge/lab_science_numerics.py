"""Small numerical solvers. Grid rows correspond to successive y coordinates."""

from bisect import bisect_right
from math import copysign, dist, e, exp, fsum, log, sqrt

from lab_core import require, tool


def _axis(x):
    require(len(x) >= 2 and all(a < b for a, b in zip(x, x[1:])), "Use at least two increasing coordinates")


def _grid(x, y, z):
    _axis(x)
    _axis(y)
    require(len(y) == len(z) and all(len(row) == len(x) for row in z), "Use y rows with x columns")


@tool("numerics.bilinear", "Bilinear interpolation on a rectangular grid, with queries given as [x,y] pairs.",
      {"x": [0, 2], "y": [0, 1], "grid": [[0, 4], [1, 7]], "queries": [[1, 0.5], [0, 1]]},
      {"values": [3, 1]})
def bilinear(x: list[float], y: list[float], grid: list[list[float]], queries: list[list[float]]):
    _grid(x, y, grid)
    require(queries and all(len(p) == 2 for p in queries), "Supply [x,y] queries")
    def locate(axis, v):
        require(axis[0] <= v <= axis[-1], "Query outside grid")
        k = min(bisect_right(axis, v)-1, len(axis)-2)
        return k, (v-axis[k])/(axis[k+1]-axis[k])
    result = []
    for qx, qy in queries:
        i, u = locate(x, qx)
        j, v = locate(y, qy)
        a, b = [(1-u)*row[i]+u*row[i+1] for row in grid[j:j+2]]
        result.append((1-v)*a+v*b)
    return dict(values=result)


@tool("numerics.grid_integral", "Surface integral and area-weighted mean on a nonuniform tensor grid by cell quadrature.",
      {"x": [0, 1, 3], "y": [0, 2], "grid": [[0, 1, 3], [2, 3, 5]]}, {"integral": 15, "mean": 2.5})
def grid_integral(x: list[float], y: list[float], grid: list[list[float]]):
    _grid(x, y, grid)
    def cells():
        for j, (p, q) in enumerate(zip(grid, grid[1:])):
            for i in range(len(x)-1):
                value = fsum([p[i], p[i+1], q[i], q[i+1]])/4
                yield value*(x[i+1]-x[i])*(y[j+1]-y[j])
    total = fsum(cells())
    return dict(integral=total, mean=total/((x[-1]-x[0])*(y[-1]-y[0])))


@tool("numerics.inverse_distance", "Interpolate scattered [x,y,value] samples using normalized inverse distance weights.",
      {"samples": [[0, 0, 10], [2, 0, 30]], "queries": [[1, 0], [0, 0]]}, {"values": [20, 10]})
def inverse_distance(samples: list[list[float]], queries: list[list[float]], power: float = 2):
    require(0 < power <= 16 and samples and all(len(p) == 3 for p in samples),
            "Use [x,y,value] samples and power in (0,16]")
    require(queries and all(len(q) == 2 for q in queries), "Use [x,y] queries")
    result = []
    for q in queries:
        d = [dist(q, p[:2]) for p in samples]
        m = min(d)
        weights = [(m/t)**power if m else int(t == 0) for t in d]
        result.append(fsum(w*p[2] for w, p in zip(weights, samples))/fsum(weights))
    return dict(values=result)


@tool("numerics.threshold_integral", "Measure time and integrated excess above a threshold by linear crossing interpolation.",
      {"time": [0, 2, 4], "values": [0, 4, 0], "threshold": 2}, {"duration": 2, "excess": 2})
def threshold_integral(time: list[float], values: list[float], threshold: float):
    _axis(time)
    require(len(time) == len(values), "One value per time stamp")
    duration = area = 0
    for i, (a, b) in enumerate(zip(values, values[1:])):
        lo, hi = sorted((a-threshold, b-threshold))
        if hi <= 0:
            continue
        span = time[i+1]-time[i]
        active = span if lo >= 0 else span*hi/(hi-lo)
        duration += active
        area += active*(hi+max(0, lo))/2
    return dict(duration=duration, excess=area, fraction=duration/(time[-1]-time[0]))


@tool("numerics.heat_rod", "Explicit 1D heat diffusion with fixed ends, spacing in m, time step in s and diffusivity in m2/s.",
      {"initial": [0, 0, 100, 0, 0], "spacing": 1, "step": 0.25, "diffusivity": 1, "steps": 2},
      {"temperatures": [0, 25, 37.5, 25, 0]})
def heat_rod(initial: list[float], spacing: float, step: float, diffusivity: float, steps: int):
    require(len(initial) >= 3 and min(spacing, step, diffusivity) > 0 and 1 <= steps <= 10000
            and len(initial)*steps <= 400000, "Use positive units and up to 400000 updates")
    ratio = diffusivity*step/spacing**2
    require(ratio <= 0.5, "Explicit diffusion needs diffusivity * step / spacing^2 <= 0.5")
    t = initial[:]
    for _ in range(steps):
        t = [t[0]]+[b+ratio*(a-2*b+c) for a, b, c in zip(t, t[1:], t[2:])]+[t[-1]]
    return dict(temperatures=t, elapsed=steps*step, fourier_number=ratio)


@tool("numerics.harmonic_grid", "Solve Laplace's equation on a uniform square-cell grid with fixed boundary values.",
      {"grid": [[0, 10, 0], [20, 0, 30], [0, 40, 0]]},
      {"solution": [[0, 10, 0], [20, 25, 30], [0, 40, 0]], "converged": True})
def harmonic_grid(grid: list[list[float]], tolerance: float = 1e-8):
    require(3 <= len(grid) <= 30 and 3 <= len(grid[0]) <= 30 and all(len(r) == len(grid[0]) for r in grid)
            and tolerance > 0, "Use a rectangular 3 to 30 by 3 to 30 grid and positive tolerance")
    u = [row[:] for row in grid]
    h, w = len(u), len(u[0])
    for sweep in range(1, 2001):
        change = 0
        for i in range(1, h-1):
            for j in range(1, w-1):
                x = (u[i-1][j]+u[i+1][j]+u[i][j-1]+u[i][j+1])/4
                change = max(change, abs(x-u[i][j]))
                u[i][j] = x
        if change <= tolerance:
            break
    return dict(solution=u, sweeps=sweep, max_update=change, converged=change <= tolerance)


@tool("numerics.quadratic_roots", "Stable real or complex roots [real,imaginary] of ax^2 + bx + c including repeated roots.",
      {"a": 1, "b": -5, "c": 6}, {"roots": [[2, 0], [3, 0]]})
def quadratic_roots(a: float, b: float, c: float):
    require(a != 0, "Leading coefficient cannot vanish")
    d = b*b-4*a*c
    if d < 0:
        re, im = -b/(2*a), sqrt(-d)/(2*abs(a))
        roots = [[re, -im], [re, im]]
    elif d == 0:
        roots = [[-b/(2*a), 0], [-b/(2*a), 0]]
    else:
        q = -0.5*(b+copysign(sqrt(d), b))
        roots = [[v, 0] for v in sorted([q/a, c/q])]
    return dict(roots=roots, discriminant=d)


@tool("numerics.lambert_w", "Solve w exp(w) = x on the principal or lower real Lambert W branch.",
      {"x": -0.2706705664732254, "branch": -1}, {"w": -2})
def lambert_w(x: float, branch: int = 0):
    require(x >= -1/e and (branch == 0 or (branch == -1 and x < 0)),
            "Principal branch needs x >= -1/e, lower branch also needs x < 0")
    if x == -1/e:
        return dict(w=-1)
    if branch == 0 and abs(x) < 1e-10:
        return dict(w=x*(1-x))
    # Logarithms keep the lower branch well conditioned near zero.
    if branch == -1:
        lo, hi = -800, -1
    elif x < 0:
        lo, hi = -1, 0
    else:
        lo, hi = 0, 30
    for _ in range(100):
        w = (lo+hi)/2
        below = log(-w)+w < log(-x) if branch == -1 else w*exp(w) < x
        if below:
            lo = w
        else:
            hi = w
    return dict(w=(lo+hi)/2)


@tool("numerics.simplex_projection", "Find nearest nonnegative weights in Euclidean distance subject to a specified total.",
      {"values": [-1, 0.3, 0.9], "total": 1}, {"weights": [0, 0.2, 0.8]})
def simplex_projection(values: list[float], total: float = 1):
    require(values and total > 0, "Provide a vector and positive target total")
    top = max(values)
    shifted = [v-top for v in values]
    cumulative = 0
    threshold = -total
    for n, x in enumerate(sorted(shifted, reverse=True), 1):
        if x <= threshold:
            break
        cumulative += x
        threshold = (cumulative-total)/n
    weights = [max(0, v-threshold) for v in shifted]
    return dict(weights=weights, distance=dist(values, weights))


@tool("numerics.aitken", "Accelerate a converging sequence with Aitken delta-squared extrapolation, null for singular steps.",
      {"sequence": [2, 1.5, 1.25, 1.125]}, {"estimates": [1, 1]})
def aitken(sequence: list[float]):
    require(len(sequence) >= 3, "Supply at least three sequence values")
    results = []
    for a, b, c in zip(sequence, sequence[1:], sequence[2:]):
        d = (c-b)-(b-a)
        results.append(a-(b-a)**2/d if d else None)
    return dict(estimates=results)


@tool("numerics.exponential_fit", "Fit y = amplitude exp(rate x) by least squares in log space with positive observations.",
      {"x": [0, 1, 2], "y": [3, 6, 12]}, {"amplitude": 3, "rate": 0.6931471805599453})
def exponential_fit(x: list[float], y: list[float]):
    n = len(x)
    require(n == len(y) >= 2 and min(y) > 0 and min(x) < max(x), "Use varying x and matched positive y")
    log_y = list(map(log, y))
    x0, y0 = fsum(x)/n, fsum(log_y)/n
    k = fsum((xi-x0)*(yi-y0) for xi, yi in zip(x, log_y))/fsum((xi-x0)**2 for xi in x)
    err = sqrt(fsum(((yi-y0)-k*(xi-x0))**2 for xi, yi in zip(x, log_y))/n)
    return dict(amplitude=exp(y0-k*x0), rate=k, log_rmse=err)


@tool("numerics.level_set", "Find every crossing, isolated touch and flat span of a level on a piecewise-linear response curve.",
      {"x": [0, 1, 2, 3, 4, 5], "values": [0, 4, 0, 2, 2, 0], "level": 2},
      {"points": [0.5, 1.5], "spans": [[3, 4]]})
def level_set(x: list[float], values: list[float], level: float):
    _axis(x)
    require(len(values) == len(x), "Match all coordinates with responses")
    spans, points = [], []
    for i, (a, b) in enumerate(zip(values, values[1:])):
        if a == b == level:
            if spans and spans[-1][1] == x[i]:
                spans[-1][1] = x[i+1]
            else:
                spans.append([x[i], x[i+1]])
        elif a == level:
            if i == 0 or values[i-1] != level:
                points.append(x[i])
        elif min(a, b) < level < max(a, b):
            points.append(x[i]+(x[i+1]-x[i])*((level-a)/(b-a)))
    if values[-1] == level and values[-2] != level:
        points.append(x[-1])
    return dict(points=points, spans=spans)
