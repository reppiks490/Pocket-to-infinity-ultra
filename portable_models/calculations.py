"""Bounded local time series and engineering models.

Schemas are exported to the browser by build.py. All time series are
oldest first, all indices zero based. Engineering predictions are idealized.
"""
import math
DESCRIPTIONS = {
    "forecast.reconcile_hierarchy": "Reconcile forecasts across a tree by weighted least squares. Use parent -1 for the root and earlier zero-based indices for other parents.",
    "forecast.online_ensemble": "Backtest sequential exponential weighting of model forecasts with clipped squared loss and combine the next predictions. Rows are times, columns are models.",
    "forecast.local_level": "Estimate a changing level with a scalar Kalman filter, retrospective smoothing and future observation intervals.",
    "forecast.seasonal_decompose": "Separate regular observations into centered moving-average trend, repeating additive seasonality and residuals.",
    "physics.beam_profile": "Calculate reactions, bending moments and deflections of a simply supported elastic beam with a point load and uniform load in SI units.",
    "physics.vibration_response": "Predict displacement and phase lag of a harmonically forced damped mass on a spring across frequencies.",
    "physics.wind_turbine_yield": "Integrate a measured turbine power curve over equally spaced wind speeds with cutout and fixed losses.",
    "physics.fin_heat_transfer": "Solve the temperature profile, efficiency and heat transfer of a rectangular cooling fin with an insulated tip.",
}


def _number(lo, hi, kind='number'):
    return dict(type=kind, minimum=lo, maximum=hi)


def _array(item, lo=1, hi=256):
    return dict(type='array', items=item, minItems=lo, maxItems=hi)


def _obj(**props):
    return dict(type='object', properties=props, additionalProperties=False, required=list(props))


_SIGNAL = _number(-1e9, 1e9)
_VAR = _number(1e-8, 1e10)
_INTERVALS = _number(2, 128, 'integer')
_LENGTH = _number(1e-5, 100)
_MODELS = _array(_SIGNAL, 2, 16)
SCHEMAS = {
    "forecast.reconcile_hierarchy": _obj(parents=_array(_number(-1, 126, 'integer'), 2, 128),
                                         forecasts=_array(_SIGNAL, 2, 128), variances=_array(_VAR, 2, 128)),
    "forecast.online_ensemble": _obj(actuals=_array(_SIGNAL), predictions=_array(_MODELS),
                                     next=_MODELS, learning_rate=_number(.0001, 100), loss_scale=_number(1e-8, 1e9)),
    "forecast.local_level": _obj(observations=_array(_SIGNAL), initial_mean=_SIGNAL,
                                 initial_variance=_VAR, process_variance=_number(0, 1e10),
                                 measurement_variance=_VAR, horizon=_number(1, 100, 'integer')),
    "forecast.seasonal_decompose": _obj(values=_array(_SIGNAL, 4, 512), period=_number(2, 128, 'integer')),
    "physics.beam_profile": _obj(span_m=_number(.001, 1000), point_load_n=_number(0, 1e9),
                                 load_position_m=_number(0, 1000), uniform_load_n_m=_number(0, 1e9),
                                 elastic_modulus_pa=_number(1e3, 1e13), second_moment_m4=_number(1e-16, 100),
                                 intervals=_INTERVALS),
    "physics.vibration_response": _obj(mass_kg=_number(1e-6, 1e9), stiffness_n_m=_number(1e-6, 1e12),
                                       damping_ns_m=_number(1e-6, 1e10), force_n=_number(0, 1e9),
                                       frequencies_hz=_array(_number(0, 1e7))),
    "physics.wind_turbine_yield": _obj(curve_speeds_m_s=_array(_number(0, 150), 2, 100),
                                      curve_power_kw=_array(_number(0, 1e5), 2, 100),
                                      cutout_m_s=_number(.1, 150), speeds_m_s=_array(_number(0, 150), 1, 512),
                                      interval_hours=_number(.0001, 24), loss_fraction=_number(0, 1)),
    "physics.fin_heat_transfer": _obj(length_m=_LENGTH, width_m=_LENGTH, thickness_m=_LENGTH,
                                     conductivity_w_mk=_number(.001, 1e5), convection_w_m2k=_number(.001, 1e6),
                                     base_c=_number(-273.15, 5000), ambient_c=_number(-273.15, 5000),
                                     intervals=_INTERVALS)
}
_Z = 1.959963984540054


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _check(s, v, field):
    if s['type'] == 'array':
        _require(type(v) is list and s['minItems'] <= len(v) <= s['maxItems'], f'Check array length for {field}')
        for x in v:
            _check(s['items'], x, field)
    else:
        _require(type(v) in (int, float) and s['minimum'] <= v <= s['maximum']
                 and (s['type'] != 'integer' or v == int(v)), f'Check numeric bounds for {field}')


def validate(route, a):
    _require(isinstance(route,str) and route in SCHEMAS, 'Unknown evidence lab route')
    props = SCHEMAS[route]['properties']
    _require(isinstance(a, dict) and props.keys() == a.keys(), 'Expected exactly the documented fields')
    for k, spec in props.items():
        _check(spec, a[k], k)
    if route == 'forecast.reconcile_hierarchy':
        parents = a['parents']
        _require(len(parents) == len(a['forecasts']) == len(a['variances']) and parents[0] == -1
                 and all(0 <= parents[i] < i for i in range(1, len(parents))),
                 'Index the root with -1, place parents before children and supply matching arrays')
    elif route == 'forecast.online_ensemble':
        _require(len(a['actuals']) == len(a['predictions'])
                 and all(len(row) == len(a['next']) for row in a['predictions']),
                 'Match prediction rows to actuals and columns to the next predictions')
    elif route == 'forecast.seasonal_decompose':
        _require(len(a['values']) >= 2*a['period'], 'At least two complete periods required')
    elif route == 'physics.beam_profile':
        _require(0 < a['load_position_m'] < a['span_m'] and a['point_load_n']+a['uniform_load_n_m'] > 0,
                 'Place the point inside the span and supply at least one positive load')
    elif route == 'physics.wind_turbine_yield':
        speeds, power = a['curve_speeds_m_s'], a['curve_power_kw']
        _require(len(speeds) == len(power) and all(x < y for x, y in zip(speeds, speeds[1:]))
                 and speeds[-1] < a['cutout_m_s'] and max(power) > 0,
                 'Supply a matched positive power curve at strictly increasing speeds below cutout')
    return a


def _interval(mean, se):
    return [mean-_Z*se, mean+_Z*se]


def _hierarchy(a):
    # Each subtree contributes a quadratic loss in its total. Combine the
    # marginal estimates bottom up, then allocate the discrepancy top down.
    base = a['forecasts']
    means, variances = base[:], a['variances'][:]
    children = [[] for _ in base]
    for i in range(1, len(base)):
        children[int(a['parents'][i])].append(i)
    for i in reversed(range(len(base))):
        c = children[i]
        if c:
            v = sum(variances[j] for j in c)
            m = sum(means[j] for j in c)
            fraction = variances[i]/(variances[i]+v)
            means[i] = (means[i]*v+m*variances[i])/(v+variances[i])
            variances[i] = fraction*v
    result = means[:]
    for i, c in enumerate(children):
        if c:
            gap = result[i]-sum(means[j] for j in c)
            total = sum(variances[j] for j in c)
            for j in c:
                result[j] += gap*(variances[j]/total)
    adjustments = [v-b for v, b in zip(result, base)]
    return dict(reconciled=result, adjustments=adjustments,
                weighted_adjustment_cost=sum(d*d/v for d, v in zip(adjustments, a['variances'])),
                assumption='Independent base forecast errors. Reconciled values can be negative.')


def _ensemble(a):
    losses = [0.]*len(a['next'])
    weights = [1/len(losses)]*len(losses)
    combined = []
    for row, actual in zip(a['predictions'], a['actuals']):
        # Score only after recording a prediction using previous observations.
        combined.append(sum(w*x for w, x in zip(weights, row)))
        for j, pred in enumerate(row):
            losses[j] += min(1, abs(pred-actual)/a['loss_scale'])**2
        lo = min(losses)
        raw = [math.exp(-a['learning_rate']*(v-lo)) for v in losses]
        total = sum(raw)
        weights = [v/total for v in raw]
    return dict(combined=combined, final_weights=weights, next_prediction=sum(w*x for w, x in zip(weights, a['next'])),
                mae=sum(abs(x-y) for x, y in zip(combined, a['actuals']))/len(combined),
                assumption='Time-ordered out-of-sample forecasts. Equal starting weights and squared errors capped at one after scaling.')


def _local_level(a):
    m, v = a['initial_mean'], a['initial_variance']
    q, r = a['process_variance'], a['measurement_variance']
    filtered, variances = [], []
    for y in a['observations']:
        v += q
        gain = v/(v+r)
        m += gain*(y-m)
        v = gain*r
        filtered.append(m)
        variances.append(v)
    smoothed = filtered[:]
    for i in reversed(range(len(filtered)-1)):
        smoothed[i] += variances[i]/(variances[i]+q)*(smoothed[i+1]-filtered[i])
    future = [v+r+i*q for i in range(1, int(a['horizon'])+1)]
    return dict(filtered=filtered, smoothed=smoothed, forecasts=[m]*len(future), measurement_variances=future,
                observation_intervals95=[_interval(m, math.sqrt(v)) for v in future],
                assumption='Gaussian random walk with independent measurement noise. Initial state precedes the first step. Smoothing uses future observations.')


def _seasonal(a):
    y, p = a['values'], int(a['period'])
    half = p//2
    trend, residuals = [None]*len(y), [None]*len(y)
    phase = [[] for _ in range(p)]
    for i in range(half, len(y)-half):
        block = y[i-half:i+half+1]
        if p % 2 == 0:
            block[0] *= .5
            block[-1] *= .5
        trend[i] = sum(block)/p
        phase[i % p].append(y[i]-trend[i])
    seasonal = [sum(group)/len(group) for group in phase]
    center = sum(seasonal)/p
    seasonal = [x-center for x in seasonal]
    adjusted = [v-seasonal[i % p] for i, v in enumerate(y)]
    for i, t in enumerate(trend):
        if t is not None:
            residuals[i] = adjusted[i]-t
    return dict(trend=trend, seasonal=seasonal, adjusted=adjusted, residuals=residuals,
                assumption='Equally spaced complete series with additive seasonality. Centered trends use future values and are unavailable at the edges.')


def _beam(a):
    length, point, pos = a['span_m'], a['point_load_n'], a['load_position_m']
    w, ei = a['uniform_load_n_m'], a['elastic_modulus_pa']*a['second_moment_m4']
    left = point*(length-pos)/length + w*length/2
    right = point*pos/length + w*length/2

    def values(x):
        # Mirror the point-load solution on the right of the load.
        t, b, sign = (x, length-pos, 1) if x <= pos else (length-x, pos, -1)
        c = point*b/(6*length*ei)
        d = c*t*((length-b)*(length+b)-t*t)
        slope = sign*c*((length-b)*(length+b)-3*t*t)
        d += w*x*(length-x)*(length*length+x*(length-x))/(24*ei)
        slope += w*(length-2*x)*(length*length+2*x*(length-x))/(24*ei)
        moment = point*b*t/length+w*x*(length-x)/2
        return d, slope, moment

    lo, hi = 0., length
    for _ in range(64):
        mid = (lo+hi)/2
        if values(mid)[1] > 0:
            lo = mid
        else:
            hi = mid
    if w and left < w*pos:
        max_x = left/w
    elif w and right < w*(length-pos):
        max_x = length-right/w
    else:
        max_x = pos
    n = int(a['intervals'])
    grid = [length*(i/n) for i in range(n+1)]
    peak = values(mid)[0]
    return dict(x_m=grid, deflection_m=[values(x)[0] for x in grid], moment_nm=[values(x)[2] for x in grid],
                left_reaction_n=left, right_reaction_n=right, max_deflection_location_m=mid,
                max_deflection_m=peak, max_moment_location_m=max_x, max_moment_nm=values(max_x)[2],
                exceeds_one_percent_span=peak > .01*length,
                assumption='Simply supported prismatic Euler-Bernoulli beam. Downward positive. Linear small-deflection estimate only. No strength or code assessment.')


def _vibration(a):
    m, k, c = a['mass_kg'], a['stiffness_n_m'], a['damping_ns_m']
    wn = math.sqrt(k/m)
    zeta = c/(2*math.sqrt(k*m))
    hz = wn/(2*math.pi)
    amplitude, phase = [], []
    for f in a['frequencies_hz']:
        w = 2*math.pi*f
        real, imag = k-m*w*w, c*w
        amplitude.append(a['force_n']/math.sqrt(real*real+imag*imag))
        phase.append(math.atan2(imag, real))
    return dict(amplitude_m=amplitude, phase_lag_rad=phase, natural_hz=hz, damping_ratio=zeta,
                resonant_hz=hz*math.sqrt(1-2*zeta*zeta) if 2*zeta*zeta < 1 else None,
                assumption='Linear single-degree-of-freedom system under steady sinusoidal force. Resonant frequency denotes a positive-frequency displacement peak.')


def _wind(a):
    speeds, power = a['curve_speeds_m_s'], a['curve_power_kw']

    def interpolate(x):
        if x < speeds[0] or x >= a['cutout_m_s']:
            return 0
        for i in range(1, len(speeds)):
            if x < speeds[i]:
                f = (x-speeds[i-1])/(speeds[i]-speeds[i-1])
                return power[i-1]*(1-f)+power[i]*f
        return power[-1]

    gross = [interpolate(x) for x in a['speeds_m_s']]
    energy = sum(gross)*a['interval_hours']
    net = energy*(1-a['loss_fraction'])
    return dict(gross_power_kw=gross, gross_energy_kwh=energy, net_energy_kwh=net,
                net_capacity_factor=net/(len(gross)*a['interval_hours']*max(power)),
                assumption='Equal intervals, linear interpolation, last power held until cutout. Peak curve power is nameplate capacity. No restart hysteresis.')


def _fin(a):
    width, thick, length = a['width_m'], a['thickness_m'], a['length_m']
    h, k = a['convection_w_m2k'], a['conductivity_w_mk']
    base, ambient = a['base_c'], a['ambient_c']
    area, perimeter = width*thick, 2*(width+thick)
    ml = length*math.sqrt(h*perimeter/(k*area))
    n = int(a['intervals'])
    efficiency = math.tanh(ml)/ml

    def temperature(t):
        # cosh(ml*(1-t))/cosh(ml) using only non-positive exponents.
        ratio = (math.exp(-ml*t)+math.exp(-ml*(2-t)))/(1+math.exp(-2*ml))
        return ambient+(base-ambient)*ratio
    return dict(x_m=[length*(i/n) for i in range(n+1)], temperature_c=[temperature(i/n) for i in range(n+1)],
                efficiency=efficiency, conductance_w_k=efficiency*h*perimeter*length,
                heat_w=efficiency*h*perimeter*length*(base-ambient), effectiveness=efficiency*perimeter*length/area,
                assumption='Steady one-dimensional conduction with constant properties, uniform convection and insulated tip. Positive heat leaves the base.')


_FUNCTIONS = {
    'forecast.reconcile_hierarchy': _hierarchy, 'forecast.online_ensemble': _ensemble,
    'forecast.local_level': _local_level, 'forecast.seasonal_decompose': _seasonal,
    'physics.beam_profile': _beam, 'physics.vibration_response': _vibration,
    'physics.wind_turbine_yield': _wind, 'physics.fin_heat_transfer': _fin
}


def compute(route, args):
    validate(route, args)
    return _FUNCTIONS[route](args)
