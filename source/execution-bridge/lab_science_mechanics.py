"""Idealized mechanics, civil engineering and hydraulics calculations in SI units."""

from math import asin, atan2, cos, degrees, fsum, hypot, pi, radians, sin, sqrt, tau

from lab_core import require, tool

_G = 9.80665


def _positive(*values):
    require(min(values) > 0, "Use strictly positive physical dimensions and parameters")


@tool("mechanics.beam_reactions", "Simply supported beam with [position m, force N] loads and optional uniform N/m loading.",
      {"span_m": 6, "loads": [[2, 300], [4, 300]], "uniform_n_m": 100},
      {"left_n": 600, "right_n": 600, "max_moment_nm": 1050, "location_m": 3})
def beam_reactions(span_m: float, loads: list[list[float]], uniform_n_m: float = 0):
    require(span_m > 0 and uniform_n_m >= 0 and all(len(row) == 2 and 0 <= row[0] <= span_m
            and row[1] >= 0 for row in loads), "Use downward loads at positions within a positive span")
    total = uniform_n_m*span_m+fsum(p for x, p in loads)
    right = uniform_n_m*span_m/2+fsum(x*p for x, p in loads)/span_m
    left = total-right
    # Moment is piecewise quadratic. Its extrema are at a load, a support
    # or a point where the interval's shear vanishes.
    candidates = {0, span_m}
    cumulative = 0
    for x, p in sorted(loads)+[[span_m, 0]]:
        candidates.add(x)
        if uniform_n_m:
            root = (left-cumulative)/uniform_n_m
            if 0 <= root <= x:
                candidates.add(root)
        cumulative += p
    def moment(s):
        return left*s-uniform_n_m*s*s/2-fsum(p*max(0, s-x) for x, p in loads)
    best = max(sorted(candidates), key=moment)
    return dict(left_n=left, right_n=right, max_moment_nm=moment(best), location_m=best)


@tool("mechanics.cantilever", "Euler-Bernoulli tip deflection, slope and root stress for a rectangular cantilever with end force.",
      {"length_m": 2, "width_m": 0.1, "height_m": 0.2, "young_pa": 200000000000, "load_n": 1000},
      {"deflection_mm": 0.2, "root_stress_mpa": 3})
def cantilever(length_m: float, width_m: float, height_m: float, young_pa: float, load_n: float):
    _positive(length_m, width_m, height_m, young_pa)
    inertia = width_m*height_m**3/12
    return dict(deflection_mm=1000*load_n*length_m**3/(3*young_pa*inertia),
                slope_rad=load_n*length_m**2/(2*young_pa*inertia),
                root_stress_mpa=load_n*length_m*height_m/(2*inertia)*1e-6)


@tool("mechanics.euler_buckling", "Elastic column critical load and slenderness from effective length factor and section properties.",
      {"length_m": 2, "factor": 1, "area_m2": 0.01, "inertia_m4": 0.000001, "young_pa": 200000000000},
      {"critical_kn": 493.4802200544679, "slenderness": 200})
def euler_buckling(length_m: float, factor: float, area_m2: float, inertia_m4: float, young_pa: float):
    _positive(length_m, factor, area_m2, inertia_m4, young_pa)
    length = length_m*factor
    return dict(critical_kn=pi**2*young_pa*inertia_m4/length**2/1000, slenderness=length*sqrt(area_m2/inertia_m4))


@tool("mechanics.shaft_torsion", "Elastic twist angle and peak shear of a solid or hollow circular shaft under torque.",
      {"outer_m": 0.1, "inner_m": 0, "length_m": 1, "shear_pa": 80000000000, "torque_nm": 1000},
      {"max_shear_mpa": 5.092958178940651, "twist_deg": 0.07295125222248319})
def shaft_torsion(outer_m: float, inner_m: float, length_m: float, shear_pa: float, torque_nm: float):
    _positive(outer_m, length_m, shear_pa)
    require(0 <= inner_m < outer_m, "Inside diameter must be smaller than outside diameter")
    polar = pi*(outer_m**4-inner_m**4)/32
    return dict(max_shear_mpa=abs(torque_nm)*outer_m/(2*polar)*1e-6,
                twist_deg=degrees(torque_nm*length_m/(shear_pa*polar)), polar_m4=polar)


@tool("mechanics.plane_stress", "Mohr circle principal stresses, in-plane shear and von Mises stress, all in MPa.",
      {"x_mpa": 80, "y_mpa": 20, "shear_mpa": 40},
      {"major_mpa": 100, "minor_mpa": 0, "von_mises_mpa": 100})
def plane_stress(x_mpa: float, y_mpa: float, shear_mpa: float):
    mean = (x_mpa+y_mpa)/2
    radius = hypot((x_mpa-y_mpa)/2, shear_mpa)
    return dict(major_mpa=mean+radius, minor_mpa=mean-radius, max_in_plane_mpa=radius,
                angle_deg=degrees(atan2(2*shear_mpa, x_mpa-y_mpa))/2 if radius else None,
                von_mises_mpa=sqrt(mean**2+3*radius**2))


@tool("mechanics.helical_spring", "Round-wire compression spring stiffness, travel and Wahl-corrected shear stress.",
      {"wire_mm": 5, "coil_mean_mm": 25, "active_turns": 10, "shear_mpa": 80000, "force_n": 100},
      {"rate_n_mm": 40, "travel_mm": 2.5})
def helical_spring(wire_mm: float, coil_mean_mm: float, active_turns: float, shear_mpa: float, force_n: float):
    _positive(wire_mm, coil_mean_mm, active_turns, shear_mpa)
    c = coil_mean_mm/wire_mm
    require(c > 1 and force_n >= 0, "Mean diameter must exceed wire diameter, load must be nonnegative")
    rate = shear_mpa*wire_mm/(8*c**3*active_turns)
    wahl = (4*c-1)/(4*c-4)+0.615/c
    return dict(rate_n_mm=rate, travel_mm=force_n/rate, shear_mpa=wahl*8*force_n*c/(pi*wire_mm**2))


@tool("mechanics.forced_vibration", "Sinusoidal force response of a damped mass-spring system at supplied frequencies in Hz.",
      {"mass_kg": 1, "spring_n_m": 100, "damping_ns_m": 2, "force_n": 10, "hz": [0, 1.5915494309189535]},
      {"amplitudes_m": [0.1, 0.5], "lag_deg": [0, 90], "damping_ratio": 0.1})
def forced_vibration(mass_kg: float, spring_n_m: float, damping_ns_m: float, force_n: float, hz: list[float]):
    _positive(mass_kg, spring_n_m, damping_ns_m)
    require(hz and min(hz) >= 0 and force_n >= 0, "Nonnegative frequencies and force amplitude required")
    xy = [(spring_n_m-mass_kg*(tau*f)**2, damping_ns_m*tau*f) for f in hz]
    return dict(amplitudes_m=[force_n/hypot(a, b) for a, b in xy], lag_deg=[degrees(atan2(b, a)) for a, b in xy],
                natural_hz=sqrt(spring_n_m/mass_kg)/tau, damping_ratio=damping_ns_m/(2*sqrt(mass_kg*spring_n_m)))


@tool("mechanics.pendulum", "Finite-amplitude pendulum period via the arithmetic-geometric mean and small-angle error.",
      {"length_m": 1, "amplitude_deg": 60, "gravity_m_s2": 9.81},
      {"period_s": 2.1528746668805163})
def pendulum(length_m: float, amplitude_deg: float, gravity_m_s2: float = _G):
    _positive(length_m, gravity_m_s2)
    require(0 < amplitude_deg < 180, "Angular amplitude must lie inside (0,180) degrees")
    a, b = 1, cos(radians(amplitude_deg)/2)
    for _ in range(15):
        a, b = (a+b)/2, sqrt(a*b)
    small = tau*sqrt(length_m/gravity_m_s2)
    return dict(period_s=small/a, small_angle_s=small, increase_pct=100*(1/a-1))


@tool("mechanics.gear_train", "Compound external gear stages [driver teeth, driven teeth] with individual efficiency factors.",
      {"stages": [[20, 60], [15, 30]], "efficiencies": [0.9, 0.8], "rpm": 1200, "torque_nm": 5},
      {"output_rpm": 200, "output_torque_nm": 21.6, "ratio": 6})
def gear_train(stages: list[list[float]], efficiencies: list[float], rpm: float, torque_nm: float):
    require(1 <= len(stages) == len(efficiencies) <= 24 and 0 < min(efficiencies) <= max(efficiencies) <= 1
            and all(len(row) == 2 and all(1 <= v <= 10000 and int(v) == v for v in row) for row in stages),
            "Use 1 to 24 positive integer gear pairs and matching efficiencies in (0,1]")
    ratio = efficiency = 1
    for (driver, driven), eta in zip(stages, efficiencies):
        ratio *= driven/driver
        efficiency *= eta
    return dict(ratio=ratio, efficiency=efficiency, reversed=bool(len(stages) % 2),
                output_rpm=rpm/ratio, output_torque_nm=torque_nm*ratio*efficiency)


@tool("mechanics.open_belt", "Exact open belt pitch length and pulley wrap angles from pitch diameters and center spacing in mm.",
      {"d1_mm": 100, "d2_mm": 100, "centers_mm": 500},
      {"length_mm": 1314.1592653589794, "small_wrap_deg": 180})
def open_belt(d1_mm: float, d2_mm: float, centers_mm: float):
    _positive(d1_mm, d2_mm, centers_mm)
    require(2*centers_mm > d1_mm+d2_mm, "Pulleys must be separated")
    diff = abs(d1_mm-d2_mm)/2
    angle = asin(diff/centers_mm)
    arc = pi*(d1_mm+d2_mm)/2+2*diff*angle
    return dict(length_mm=2*sqrt(centers_mm**2-diff**2)+arc,
                small_wrap_deg=180-2*degrees(angle), large_wrap_deg=180+2*degrees(angle))


@tool("mechanics.bearing_life", "Basic L10 rolling bearing life for variable [load N,rpm,hours] duty cycles.",
      {"dynamic_n": 10000, "cycle": [[5000, 1000, 2], [5000, 2000, 1]]},
      {"million_revolutions": 8, "life_hours": 100, "equivalent_n": 5000})
def bearing_life(dynamic_n: float, cycle: list[list[float]], roller: bool = False):
    require(dynamic_n > 0 and cycle and all(len(row) == 3 and min(row) > 0 for row in cycle),
            "Supply positive load rating and positive [load,rpm,hours] triples")
    p = 10/3 if roller else 3
    weight = fsum(rpm*t for load, rpm, t in cycle)
    equivalent = (fsum(load**p*rpm*t for load, rpm, t in cycle)/weight)**(1/p)
    life = (dynamic_n/equivalent)**p
    return dict(equivalent_n=equivalent, million_revolutions=life,
                life_hours=life*1e6*fsum(t for load, rpm, t in cycle)/(60*weight))


@tool("mechanics.contact_impact", "One-dimensional collision with a restitution coefficient and momentum-conserving velocities.",
      {"left_kg": 2, "right_kg": 1, "left_m_s": 3, "right_m_s": 0, "restitution": 0.5},
      {"after_m_s": [1.5, 3], "energy_loss_j": 2.25})
def contact_impact(left_kg: float, right_kg: float, left_m_s: float, right_m_s: float, restitution: float):
    _positive(left_kg, right_kg)
    speed = left_m_s-right_m_s
    require(0 <= restitution <= 1 and speed > 0, "Use approaching bodies and restitution in [0,1]")
    reduced = left_kg*right_kg/(left_kg+right_kg)
    impulse = reduced*(1+restitution)*speed
    return dict(after_m_s=[left_m_s-impulse/left_kg, right_m_s+impulse/right_kg], impulse_ns=impulse,
                energy_loss_j=reduced*(1-restitution**2)*speed**2/2)


@tool("mechanics.lift_power", "Hoist cycle input energy and peak mechanical power under trapezoidal speed control.",
      {"mass_kg": 100, "height_m": 5, "duration_s": 6, "ramp_s": 1, "efficiency": 0.8},
      {"peak_speed_m_s": 1, "input_j": 6129.15625, "peak_w": 1080.665})
def lift_power(mass_kg: float, height_m: float, duration_s: float, ramp_s: float, efficiency: float):
    _positive(mass_kg, height_m, duration_s, ramp_s, efficiency)
    v = height_m/(duration_s-ramp_s) if duration_s > ramp_s else 0
    require(2*ramp_s <= duration_s and v/ramp_s <= _G and efficiency <= 1,
            "Symmetric ramps must fit the cycle without negative lifting force")
    return dict(peak_speed_m_s=v, input_j=mass_kg*_G*height_m/efficiency, peak_w=mass_kg*(_G+v/ramp_s)*v)


@tool("civil.manning_channel", "Manning open-channel flow through a trapezoidal section using SI slope and horizontal side run per rise.",
      {"bottom_m": 2, "depth_m": 1, "side_run": 0, "slope": 0.0004, "roughness": 0.02},
      {"radius_m": 0.5, "flow_m3_s": 1.2599210498948732})
def manning_channel(bottom_m: float, depth_m: float, side_run: float, slope: float, roughness: float):
    _positive(depth_m, slope, roughness)
    require(min(bottom_m, side_run) >= 0 and max(bottom_m, side_run) > 0, "Section must have positive area")
    area = (bottom_m+depth_m*side_run)*depth_m
    radius = area/(bottom_m+2*depth_m*hypot(1, side_run))
    velocity = radius**(2/3)*sqrt(slope)/roughness
    return dict(area_m2=area, radius_m=radius, velocity_m_s=velocity, flow_m3_s=area*velocity)


@tool("civil.hydraulic_jump", "Rectangular open-channel hydraulic jump downstream depth and energy head loss.",
      {"depth_m": 1, "velocity_m_s": 6.2631142413339385},
      {"froude": 2, "downstream_m": 2.3722813232690143})
def hydraulic_jump(depth_m: float, velocity_m_s: float):
    _positive(depth_m, velocity_m_s)
    fr = velocity_m_s/sqrt(_G*depth_m)
    require(fr > 1, "Incoming flow must be supercritical")
    h = depth_m*(sqrt(1+8*fr**2)-1)/2
    return dict(froude=fr, downstream_m=h, loss_m=(h-depth_m)**3/(4*h*depth_m))


@tool("civil.tank_drain", "Torricelli drain time and initial discharge for a constant-section tank through a small bottom orifice.",
      {"area_m2": 2, "orifice_m2": 0.01, "head_m": 2, "finish_m": 0.5, "coefficient": 0.6},
      {"drained_m3": 3, "initial_l_s": 37.57868544800363})
def tank_drain(area_m2: float, orifice_m2: float, head_m: float, finish_m: float, coefficient: float):
    _positive(area_m2, orifice_m2, head_m, coefficient)
    require(0 <= finish_m < head_m and orifice_m2 < area_m2 and coefficient <= 1,
            "Require decreasing head, a smaller outlet and discharge coefficient at most one")
    q = coefficient*orifice_m2*sqrt(2*_G)
    return dict(seconds=2*area_m2*(sqrt(head_m)-sqrt(finish_m))/q, drained_m3=area_m2*(head_m-finish_m),
                initial_l_s=1000*q*sqrt(head_m))


@tool("civil.hydrostatic_gate", "Force and center of pressure below a liquid surface for a vertical rectangular gate.",
      {"width_m": 3, "height_m": 2, "top_depth_m": 0, "density_kg_m3": 1000},
      {"force_kn": 58.8399, "center_depth_m": 4/3})
def hydrostatic_gate(width_m: float, height_m: float, top_depth_m: float, density_kg_m3: float):
    _positive(width_m, height_m, density_kg_m3)
    require(top_depth_m >= 0, "Gate must be fully submerged")
    d = top_depth_m+height_m/2
    return dict(force_kn=density_kg_m3*_G*width_m*height_m*d/1000, center_depth_m=d+height_m**2/(12*d))


@tool("civil.rational_runoff", "Rational method peak storm runoff from [area hectares, runoff coefficient] land uses and mm/h intensity.",
      {"zones": [[2, 0.8], [3, 0.3]], "rain_mm_h": 36},
      {"runoff_m3_s": 0.25, "weighted_coefficient": 0.5})
def rational_runoff(zones: list[list[float]], rain_mm_h: float):
    require(rain_mm_h >= 0 and zones and all(len(z) == 2 and z[0] > 0 and 0 <= z[1] <= 1 for z in zones),
            "Use positive areas, coefficients in [0,1] and nonnegative intensity")
    equivalent = fsum(a*c for a, c in zones)
    return dict(runoff_m3_s=equivalent*rain_mm_h/360, weighted_coefficient=equivalent/fsum(a for a, c in zones))


@tool("civil.earthworks", "Estimate cut and fill volumes by average end areas from [station m, cut m2, fill m2] rows.",
      {"sections": [[0, 2, 0], [10, 0, 2], [20, 0, 4]], "yield_factor": 0.9},
      {"cut_m3": 10, "fill_m3": 40, "import_m3": 31})
def earthworks(sections: list[list[float]], yield_factor: float = 1):
    require(yield_factor > 0 and len(sections) > 1 and all(len(r) == 3 and min(r[1:]) >= 0 for r in sections),
            "Use stations with nonnegative end areas and positive compacted yield")
    cut = fill = 0
    for a, b in zip(sections, sections[1:]):
        length = b[0]-a[0]
        require(length > 0, "Stations must increase")
        cut += length*(a[1]+b[1])/2
        fill += length*(a[2]+b[2])/2
    surplus = cut*yield_factor-fill
    return dict(cut_m3=cut, fill_m3=fill, import_m3=max(0, -surplus), surplus_m3=max(0, surplus))


@tool("civil.vertical_curve", "Parabolic road profile elevations and crest or sag station for decimal approach and exit grades.",
      {"start_m": 100, "length_m": 200, "grade_in": 0.05, "grade_out": -0.05, "offsets_m": [0, 100, 200]},
      {"elevations_m": [100, 102.5, 100], "turning_offset_m": 100})
def vertical_curve(start_m: float, length_m: float, grade_in: float, grade_out: float, offsets_m: list[float]):
    require(length_m > 0 and offsets_m and 0 <= min(offsets_m) <= max(offsets_m) <= length_m,
            "Use offsets within a positive curve length")
    k = (grade_out-grade_in)/length_m
    turn = -grade_in/k if k else None
    return dict(elevations_m=[start_m+x*(grade_in+k*x/2) for x in offsets_m],
                turning_offset_m=turn if turn is not None and 0 <= turn <= length_m else None)


@tool("civil.rankine_pressure", "Rankine active earth thrust and resultant height behind a smooth wall with level dry backfill.",
      {"height_m": 3, "unit_kn_m3": 18, "friction_deg": 30, "surcharge_kpa": 10},
      {"coefficient": 1/3, "force_kn_m": 37, "height_above_base_m": 42/37})
def rankine_pressure(height_m: float, unit_kn_m3: float, friction_deg: float, surcharge_kpa: float = 0):
    _positive(height_m, unit_kn_m3)
    require(0 <= friction_deg < 89 and surcharge_kpa >= 0, "Use friction angle in [0,89) and nonnegative surcharge")
    s = sin(radians(friction_deg))
    k = (1-s)/(1+s)
    a, b = k*height_m**2*unit_kn_m3/2, k*surcharge_kpa*height_m
    return dict(coefficient=k, force_kn_m=a+b, height_above_base_m=height_m*(a/3+b/2)/(a+b))


@tool("civil.layer_settlement", "One-dimensional constrained compression from [thickness m, stress increment kPa, modulus MPa] layers.",
      {"layers": [[2, 100, 10], [3, 50, 30]]}, {"settlement_mm": 25, "layers_mm": [20, 5]})
def layer_settlement(layers: list[list[float]]):
    require(layers and all(len(r) == 3 and r[0] > 0 and r[1] >= 0 and r[2] > 0 for r in layers),
            "Use positive thickness and modulus with nonnegative stress increment")
    parts = [h*q/m for h, q, m in layers]
    return dict(settlement_mm=fsum(parts), layers_mm=parts)
