"""Idealized circuit and electronics models. Quantities use SI units unless labeled."""

from math import atan, atan2, degrees, fsum, hypot, log, log10, pi, sqrt, tau

from lab_core import require, tool


def _positive(*values):
    require(min(values) > 0, "All component values must be positive")


@tool("circuit.nodal_dc", "Resistive DC network with [node,node,ohms] edges and amp injections at nodes 1..n. Node 0 is ground.",
      {"resistors": [[0, 1, 100], [1, 2, 100], [2, 0, 100]], "injections_a": [0.03, 0]},
      {"volts": [0, 2, 1], "currents_a": [-0.02, 0.01, 0.01], "power_w": 0.06})
def nodal_dc(resistors: list[list[float]], injections_a: list[float]):
    n = len(injections_a)
    require(1 <= n <= 50 and resistors and all(len(edge) == 3 for edge in resistors),
            "Use 1 to 50 non-ground nodes and resistor triples")
    matrix = [[0.0]*n+[current] for current in injections_a]
    edges = []
    for i, j, resistance in resistors:
        require(0 <= i <= n and 0 <= j <= n and int(i) == i and int(j) == j and i != j
                and 1e-9 <= resistance <= 1e12, "Use distinct valid nodes and 1e-9 to 1e12 ohms")
        i, j = int(i), int(j)
        edges.append((i, j, resistance))
        for a, b in [(i, j), (j, i)]:
            if a:
                matrix[a-1][a-1] += 1/resistance
                if b:
                    matrix[a-1][b-1] -= 1/resistance
    # A positive definite conductance matrix admits elimination without
    # pivoting. Compare each pivot to its original node conductance.
    diagonal = [row[i] for i, row in enumerate(matrix)]
    for i, row in enumerate(matrix):
        require(row[i] > diagonal[i]*1e-13, "Floating node or ill-conditioned conductance matrix")
        scale = row[i]
        row[:] = [v/scale for v in row]
        for j, other in enumerate(matrix):
            if i != j:
                factor = other[i]
                other[:] = [v-factor*w for v, w in zip(other, row)]
    volts = [0]+[row[-1] for row in matrix]
    currents = [(volts[i]-volts[j])/r for i, j, r in edges]
    return dict(volts=volts, currents_a=currents, power_w=fsum(i*i*r for i, (_, _, r) in zip(currents, edges)))


@tool("circuit.loaded_divider", "Calculate voltage-divider loading error and Thevenin resistance with a finite input load.",
      {"supply_v": 12, "top_ohm": 1000, "bottom_ohm": 1000, "load_ohm": 1000},
      {"open_v": 6, "loaded_v": 4, "thevenin_ohm": 500})
def loaded_divider(supply_v: float, top_ohm: float, bottom_ohm: float, load_ohm: float):
    _positive(top_ohm, bottom_ohm, load_ohm)
    open_v = supply_v*bottom_ohm/(top_ohm+bottom_ohm)
    r = top_ohm*bottom_ohm/(top_ohm+bottom_ohm)
    return dict(open_v=open_v, loaded_v=open_v*load_ohm/(load_ohm+r), thevenin_ohm=r, loss_fraction=r/(r+load_ohm))


@tool("circuit.wheatstone", "Wheatstone bridge differential and common mode voltages for two [upper, lower] ohm arms.",
      {"supply_v": 10, "left": [100, 100], "right": [150, 100]},
      {"differential_v": 1, "common_v": 4.5, "supply_a": 0.09})
def wheatstone(supply_v: float, left: list[float], right: list[float]):
    require(len(left) == len(right) == 2 and min(left+right) > 0, "Use two positive resistors per arm")
    x, y = [supply_v*r[1]/sum(r) for r in (left, right)]
    return dict(differential_v=x-y, common_v=(x+y)/2, supply_a=supply_v*(1/sum(left)+1/sum(right)))


@tool("circuit.resistor_bands", "Decode a four or five band resistor color code, tolerance and min/max resistance in ohms.",
      {"bands": ["yellow", "violet", "red", "gold"]}, {"ohms": 4700, "tolerance_pct": 5, "min_ohm": 4465})
def resistor_bands(bands: list[str]):
    digits = "black brown red orange yellow green blue violet gray white".split()
    tolerance = {"brown": 1, "red": 2, "green": 0.5, "blue": 0.25, "violet": 0.1,
                 "gray": 0.05, "gold": 5, "silver": 10}
    multipliers = {**{color: i for i, color in enumerate(digits)}, "gold": -1, "silver": -2}
    colors = [s.strip().lower().replace("grey", "gray") for s in bands]
    require(len(colors) in (4, 5) and all(c in digits for c in colors[:-2]) and colors[0] != "black"
            and colors[-2] in multipliers and colors[-1] in tolerance, "Invalid digits, multiplier or tolerance color")
    code = int("".join(str(digits.index(c)) for c in colors[:-2]))
    r, pct = code*10**multipliers[colors[-2]], tolerance[colors[-1]]
    return dict(ohms=r, tolerance_pct=pct, min_ohm=r*(1-pct/100), max_ohm=r*(1+pct/100))


@tool("circuit.preferred_pair", "Search E12 resistor values in series or parallel to approximate a target resistance.",
      {"target_ohm": 1470, "low_ohm": 470, "high_ohm": 1000}, {"ohms": 1470, "pair": [470, 1000]})
def preferred_pair(target_ohm: float, low_ohm: float = 1, high_ohm: float = 1e6):
    require(target_ohm > 0 and 0.1 <= low_ohm <= high_ohm <= 1e9, "Choose positive target and 0.1 to 1e9 ohm bounds")
    series = [10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82]
    values = [m*10**d for d in range(-2, 9) for m in series if low_ohm <= m*10**d <= high_ohm]
    require(values, "No E12 resistor in the selected range")
    error, mode, a, b, r = min((abs(r-target_ohm), mode, a, b, r) for i, a in enumerate(values) for b in values[i:]
                                for mode, r in [("series", a+b), ("parallel", a*b/(a+b))])
    return dict(pair=[a, b], connection=mode, ohms=r, error_pct=100*error/target_ohm)


@tool("circuit.series_rlc", "Series RLC impedance, phase and quality factor with ohms, henries, farads and Hz.",
      {"ohm": 10, "henry": 0.01, "farad": 0.0001, "hz": 159.15494309189535},
      {"magnitude_ohm": 10, "phase_deg": 0, "quality": 1})
def series_rlc(ohm: float, henry: float, farad: float, hz: float):
    _positive(ohm, henry, farad, hz)
    x = tau*hz*henry-1/(tau*hz*farad)
    return dict(reactance_ohm=x, magnitude_ohm=hypot(ohm, x), phase_deg=degrees(atan2(x, ohm)),
                resonance_hz=1/(tau*sqrt(henry*farad)), quality=sqrt(henry/farad)/ohm, bandwidth_hz=ohm/(tau*henry))


@tool("circuit.rc_bode", "AC magnitude and phase of a buffered cascade of identical RC low-pass stages.",
      {"ohm": 1000, "farad": 0.000001, "hz": [0, 159.15494309189535], "stages": 2},
      {"gain": [1, 0.5], "phase_deg": [0, -90]})
def rc_bode(ohm: float, farad: float, hz: list[float], stages: int = 1):
    require(ohm > 0 and farad > 0 and hz and min(hz) >= 0 and 1 <= stages <= 20, "Check R, C, frequencies and stage count")
    corner = 1/(tau*ohm*farad)
    return dict(cutoff_hz=corner*sqrt(2**(1/stages)-1),
                gain=[hypot(1, f/corner)**(-stages) for f in hz],
                phase_deg=[-stages*degrees(atan(f/corner)) for f in hz])


@tool("circuit.astable_timer", "Ideal 555 timer astable high and low pulse lengths, repetition rate and duty cycle.",
      {"ra_ohm": 1000, "rb_ohm": 1000, "cap_f": 0.000001},
      {"duty": 2/3, "hz": 480.8983469629878})
def astable_timer(ra_ohm: float, rb_ohm: float, cap_f: float):
    _positive(ra_ohm, rb_ohm, cap_f)
    high, low = log(2)*(ra_ohm+rb_ohm)*cap_f, log(2)*rb_ohm*cap_f
    return dict(high_s=high, low_s=low, hz=1/(high+low), duty=high/(high+low))


@tool("circuit.opamp_bandwidth", "Non-inverting amplifier gain, gain-bandwidth and slew-rate limits for sine signals.",
      {"feedback_ohm": 9000, "ground_ohm": 1000, "gbw_hz": 1000000, "slew_v_us": 1, "input_peak_v": 0.2},
      {"gain": 10, "small_signal_hz": 100000, "max_hz": 79577.47154594767})
def opamp_bandwidth(feedback_ohm: float, ground_ohm: float, gbw_hz: float, slew_v_us: float, input_peak_v: float):
    _positive(ground_ohm, gbw_hz, slew_v_us, input_peak_v)
    require(feedback_ohm >= 0, "Feedback resistance cannot be negative")
    gain = 1+feedback_ohm/ground_ohm
    small = gbw_hz/gain
    slew = slew_v_us*1e6/(tau*gain*input_peak_v)
    return dict(gain=gain, small_signal_hz=small, slew_limit_hz=slew, max_hz=min(small, slew))


@tool("circuit.ideal_transformer", "Ideal transformer RMS output and reflected resistive load from primary and secondary turns.",
      {"primary": 100, "secondary": 20, "input_v": 20, "load_ohm": 8},
      {"output_v": 4, "primary_a": 0.1, "reflected_ohm": 200})
def ideal_transformer(primary: int, secondary: int, input_v: float, load_ohm: float):
    _positive(primary, secondary, input_v, load_ohm)
    ratio = primary/secondary
    return dict(output_v=input_v/ratio, secondary_a=input_v/ratio/load_ohm,
                primary_a=input_v/ratio**2/load_ohm, reflected_ohm=load_ohm*ratio**2)


@tool("circuit.power_factor", "Estimate single-phase shunt capacitance to improve lagging power factor at a specified line Hz.",
      {"watts": 1000, "volts": 100, "hz": 50, "current_pf": 0.8, "target_pf": 1},
      {"reactive_var": 750, "before_a": 12.5, "after_a": 10})
def power_factor(watts: float, volts: float, hz: float, current_pf: float, target_pf: float):
    _positive(watts, volts, hz)
    require(0 < current_pf <= target_pf <= 1, "Require 0 < current PF <= target PF <= 1")
    q = watts*(sqrt(1-current_pf**2)/current_pf - sqrt(1-target_pf**2)/target_pf)
    return dict(reactive_var=q, capacitance_f=q/(tau*hz*volts**2),
                before_a=watts/(volts*current_pf), after_a=watts/(volts*target_pf))


@tool("circuit.wire_loss", "Round-trip cable resistance, DC voltage drop and heat loss using resistivity in ohm meters.",
      {"one_way_m": 10, "area_mm2": 2, "amps": 5, "resistivity": 1.7e-8},
      {"ohms": 0.17, "drop_v": 0.85, "watts": 4.25})
def wire_loss(one_way_m: float, area_mm2: float, amps: float, resistivity: float = 1.724e-8):
    _positive(one_way_m, area_mm2, resistivity)
    require(amps >= 0, "Current magnitude cannot be negative")
    r = 2*one_way_m*resistivity*1e6/area_mm2
    return dict(ohms=r, drop_v=amps*r, watts=amps**2*r)


@tool("circuit.skin_depth", "AC penetration depth and surface resistance of a good conductor with supplied resistivity and permeability.",
      {"hz": 1000000, "resistivity": 1.724e-8}, {"depth_m": 6.608284962821108e-5})
def skin_depth(hz: float, resistivity: float, relative_mu: float = 1):
    _positive(hz, resistivity, relative_mu)
    depth = sqrt(resistivity/(pi*hz*4e-7*pi*relative_mu))
    return dict(depth_m=depth, surface_ohm=resistivity/depth)


@tool("circuit.junction_temperature", "Steady state semiconductor junction temperature and thermal headroom for a series cooling path.",
      {"ambient_c": 25, "watts": 5, "path_k_w": [2, 0.5, 3.5], "limit_c": 100},
      {"junction_c": 55, "headroom_c": 45, "max_w": 12.5})
def junction_temperature(ambient_c: float, watts: float, path_k_w: list[float], limit_c: float):
    require(path_k_w and min(path_k_w) >= 0 and max(path_k_w) > 0 and watts >= 0 and -273.15 <= ambient_c < limit_c,
            "Use nonnegative dissipation and thermal resistances with a limit above ambient")
    resistance = fsum(path_k_w)
    t = ambient_c+watts*resistance
    return dict(junction_c=t, headroom_c=limit_c-t, max_w=(limit_c-ambient_c)/resistance)


@tool("circuit.buck_ripple", "Ideal continuous-conduction buck converter inductor current ripple and capacitive voltage ripple.",
      {"input_v": 12, "output_v": 6, "load_a": 2, "inductor_h": 0.0001, "capacitor_f": 0.00001, "hz": 100000},
      {"duty": 0.5, "ripple_a": 0.3, "ripple_v": 0.0375})
def buck_ripple(input_v: float, output_v: float, load_a: float, inductor_h: float, capacitor_f: float, hz: float):
    _positive(input_v, output_v, load_a, inductor_h, capacitor_f, hz)
    require(input_v > output_v, "Buck converter requires input above output")
    duty = output_v/input_v
    ripple = (input_v-output_v)*duty/(inductor_h*hz)
    require(load_a > ripple/2, "Load outside continuous-conduction model")
    return dict(duty=duty, ripple_a=ripple, peak_a=load_a+ripple/2, ripple_v=ripple/(8*hz*capacitor_f))


@tool("circuit.thermal_noise", "Johnson-Nyquist open-circuit RMS noise and available noise power over a bandwidth.",
      {"kelvin": 300, "ohm": 1000, "band_hz": 10000},
      {"rms_nv": 407.03547756921633})
def thermal_noise(kelvin: float, ohm: float, band_hz: float):
    _positive(kelvin, ohm, band_hz)
    power = 1.380649e-23*kelvin*band_hz
    return dict(rms_nv=1e9*sqrt(4*power*ohm), available_w=power)


@tool("circuit.reflection", "Reflection coefficient, standing wave ratio and return loss for a complex impedance load.",
      {"line_ohm": 50, "resistance": 100, "reactance": 0},
      {"vswr": 2, "reflected_fraction": 1/9, "return_loss_db": 9.542425094393248})
def reflection(line_ohm: float, resistance: float, reactance: float):
    require(line_ohm > 0 and resistance >= 0, "Positive line impedance and passive load required")
    z = complex(resistance, reactance)
    rho = (z-line_ohm)/(z+line_ohm)
    mag = min(1, abs(rho)) if resistance else 1
    return dict(real=rho.real, imag=rho.imag, reflected_fraction=mag**2, vswr=(1+mag)/(1-mag) if mag < 1 else None,
                return_loss_db=-20*log10(mag) if mag else None)


@tool("circuit.cascade_noise", "Friis noise figure and gain of cascaded linear stages from [gain dB, noise figure dB] rows.",
      {"stages": [[10, 0], [20, 10]]}, {"gain_db": 30, "noise_factor": 1.9})
def cascade_noise(stages: list[list[float]]):
    require(stages and all(len(r) == 2 and -200 <= r[0] <= 200 and 0 <= r[1] <= 200 for r in stages),
            "Use gain from -200 to 200 dB and noise figures from 0 to 200 dB")
    gain, noise = 0, 1
    for gain_db, nf in stages:
        require(abs(gain) <= 2500, "Cumulative gain exceeds numerical range")
        noise += (10**(nf/10)-1)*10**(-gain/10)
        gain += gain_db
    return dict(gain_db=gain, noise_factor=noise, noise_figure_db=10*log10(noise))


@tool("circuit.thermistor", "Estimate NTC thermistor temperature from resistance using the beta parameter equation.",
      {"ohm": 5000, "reference_ohm": 10000, "reference_c": 25, "beta_k": 3950},
      {"temperature_c": 41.4602347981853})
def thermistor(ohm: float, reference_ohm: float, reference_c: float, beta_k: float):
    _positive(ohm, reference_ohm, reference_c+273.15, beta_k)
    inv = 1/(reference_c+273.15)+(log(ohm)-log(reference_ohm))/beta_k
    require(inv > 0, "Resistance outside physical model")
    return dict(temperature_c=1/inv-273.15)


@tool("circuit.toroid", "Estimate toroidal coil inductance, flux density and stored energy for a linear magnetic core.",
      {"turns": 100, "area_mm2": 100, "path_mm": 100, "relative_mu": 100, "amps": 1},
      {"inductance_mh": 1.2566370614359172, "tesla": 0.12566370614359174})
def toroid(turns: int, area_mm2: float, path_mm: float, relative_mu: float, amps: float):
    _positive(turns, area_mm2, path_mm, relative_mu)
    mu = 4*pi*1e-7*relative_mu
    inductance = mu*turns**2*area_mm2*1e-3/path_mm
    return dict(inductance_mh=inductance*1000, tesla=mu*turns*amps*1000/path_mm, joules=inductance*amps**2/2)
