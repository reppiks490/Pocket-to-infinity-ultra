"""Idealized heat transfer and thermodynamics calculations."""

from math import expm1, fsum, log, log1p, pi, sqrt, tanh, tau

from lab_core import require, tool


def _positive(*values):
    require(min(values) > 0, "Physical parameters must be positive")


@tool("thermal.calorimetry", "Insulated mixing equilibrium of [mass kg, specific heat J/kg/K, temperature C] without phase changes.",
      {"bodies": [[1, 4000, 80], [2, 4000, 20]]}, {"temperature_c": 40, "absorbed_j": [-160000, 160000]})
def calorimetry(bodies: list[list[float]]):
    require(len(bodies) >= 2 and all(len(b) == 3 and min(b[:2]) > 0 and b[2] >= -273.15 for b in bodies),
            "Use physical masses, heat capacities and initial temperatures")
    total = fsum(m*c for m, c, t in bodies)
    equilibrium = fsum(m*c*t for m, c, t in bodies)/total
    return dict(temperature_c=equilibrium, absorbed_j=[m*c*(equilibrium-t) for m, c, t in bodies])


@tool("thermal.contact_temperature", "Initial interface temperature for perfect contact between semi-infinite solids with given thermal effusivities.",
      {"temp_a_c": 70, "temp_b_c": 10, "effusivity_a": 1000, "effusivity_b": 2000, "time_s": 1},
      {"contact_c": 30, "heat_flux_w_m2": 22567.583341910253})
def contact_temperature(temp_a_c: float, temp_b_c: float, effusivity_a: float, effusivity_b: float, time_s: float):
    _positive(effusivity_a, effusivity_b, time_s)
    require(min(temp_a_c, temp_b_c) >= -273.15, "Temperature below absolute zero")
    contact = (temp_a_c*effusivity_a+temp_b_c*effusivity_b)/(effusivity_a+effusivity_b)
    return dict(contact_c=contact, heat_flux_w_m2=effusivity_a*(temp_a_c-contact)/sqrt(pi*time_s))


@tool("thermal.pipe_insulation", "Radial conduction and exterior convection through cylindrical insulation for a fixed pipe surface temperature.",
      {"radius_m": 0.05, "thickness_m": 0.05, "k_w_mk": 0.1, "film_w_m2k": 10, "surface_c": 100, "ambient_c": 20},
      {"critical_radius_m": 0.01, "loss_w_m": 63.37472248460912})
def pipe_insulation(radius_m: float, thickness_m: float, k_w_mk: float, film_w_m2k: float,
                    surface_c: float, ambient_c: float):
    _positive(radius_m, k_w_mk, film_w_m2k)
    require(thickness_m >= 0 and min(surface_c, ambient_c) >= -273.15, "Invalid insulation thickness or temperature")
    cond = log1p(thickness_m/radius_m)/(tau*k_w_mk)
    conv = 1/(tau*(radius_m+thickness_m)*film_w_m2k)
    loss = (surface_c-ambient_c)/(cond+conv)
    return dict(loss_w_m=loss, outside_c=ambient_c+loss*conv, critical_radius_m=k_w_mk/film_w_m2k)


@tool("thermal.straight_fin", "Heat loss and efficiency of an insulated-tip cooling fin with a constant cross section.",
      {"length_m": 0.1, "perimeter_m": 0.1, "area_m2": 0.0001, "k_w_mk": 100, "film_w_m2k": 10, "delta_k": 50},
      {"efficiency": 0.7615941559557649, "watts": 3.8079707797788243})
def straight_fin(length_m: float, perimeter_m: float, area_m2: float, k_w_mk: float,
                 film_w_m2k: float, delta_k: float):
    _positive(length_m, perimeter_m, area_m2, k_w_mk, film_w_m2k)
    m = sqrt(film_w_m2k*perimeter_m/(k_w_mk*area_m2))
    efficiency = tanh(m*length_m)/(m*length_m)
    return dict(efficiency=efficiency, watts=efficiency*film_w_m2k*perimeter_m*length_m*delta_k)


@tool("thermal.latent_storage", "Heating energy through a material phase transition including solid and liquid sensible heat.",
      {"mass_kg": 2, "start_c": -10, "transition_c": 0, "final_c": 20, "solid_kj_kgk": 2.1,
       "liquid_kj_kgk": 4.2, "latent_kj_kg": 334}, {"energy_kj": 878, "latent_kj": 668})
def latent_storage(mass_kg: float, start_c: float, transition_c: float, final_c: float,
                   solid_kj_kgk: float, liquid_kj_kgk: float, latent_kj_kg: float):
    _positive(mass_kg, solid_kj_kgk, liquid_kj_kgk, latent_kj_kg)
    require(-273.15 <= start_c <= transition_c <= final_c, "Heating interval must include the melting point")
    sensible = mass_kg*((transition_c-start_c)*solid_kj_kgk+(final_c-transition_c)*liquid_kj_kgk)
    latent = mass_kg*latent_kj_kg
    return dict(energy_kj=sensible+latent, latent_kj=latent, sensible_kj=sensible)


@tool("thermal.expansion_gap", "Estimate expansion clearance or compressive stress after free thermal strain closes a gap.",
      {"length_m": 2, "alpha_ppm_k": 12, "rise_k": 100, "gap_mm": 1, "young_gpa": 200},
      {"free_mm": 2.4, "compression_mpa": 140})
def expansion_gap(length_m: float, alpha_ppm_k: float, rise_k: float, gap_mm: float, young_gpa: float):
    _positive(length_m, young_gpa)
    require(gap_mm >= 0, "Gap cannot be negative")
    free = length_m*alpha_ppm_k*rise_k*0.001
    return dict(free_mm=free, remaining_mm=max(0, gap_mm-free), compression_mpa=max(0, free-gap_mm)*young_gpa/length_m)


@tool("thermal.degree_days", "Calculate heating and cooling degree days from daily mean temperatures and separate base temperatures.",
      {"daily_c": [10, 14, 18, 22, 26], "heating_base_c": 18, "cooling_base_c": 20},
      {"heating": 12, "cooling": 8})
def degree_days(daily_c: list[float], heating_base_c: float, cooling_base_c: float):
    require(daily_c and heating_base_c <= cooling_base_c and min(min(daily_c), heating_base_c) >= -273.15,
            "Check daily temperatures and heating/cooling bases")
    return dict(heating=fsum(max(0, heating_base_c-t) for t in daily_c),
                cooling=fsum(max(0, t-cooling_base_c) for t in daily_c))


@tool("thermal.refrigeration_cycle", "Vapor compression cooling and condenser heat rates from refrigerant enthalpies in kJ/kg.",
      {"suction": 400, "discharge": 450, "liquid": 250, "mass_kg_s": 0.1},
      {"compressor_kw": 5, "cooling_kw": 15, "heat_rejected_kw": 20, "cop": 3})
def refrigeration_cycle(suction: float, discharge: float, liquid: float, mass_kg_s: float):
    require(discharge > suction > liquid and mass_kg_s > 0, "Require discharge > suction > liquid and positive flow")
    work = (discharge-suction)*mass_kg_s
    cooling = (suction-liquid)*mass_kg_s
    return dict(compressor_kw=work, cooling_kw=cooling, heat_rejected_kw=cooling+work, cop=cooling/work)


@tool("thermal.gas_compressor", "Ideal-gas compressor discharge temperature and specific work with isentropic efficiency.",
      {"inlet_k": 300, "pressure_ratio": 4, "gamma": 2, "cp_kj_kgk": 1, "efficiency": 0.8},
      {"actual_k": 675, "work_kj_kg": 375})
def gas_compressor(inlet_k: float, pressure_ratio: float, gamma: float, cp_kj_kgk: float, efficiency: float):
    _positive(inlet_k, cp_kj_kgk)
    require(pressure_ratio >= 1 and gamma > 1 and 0 < efficiency <= 1, "Check gas properties and pressure ratio")
    rise = inlet_k*expm1((gamma-1)/gamma*log(pressure_ratio))
    return dict(isentropic_k=inlet_k+rise, actual_k=inlet_k+rise/efficiency, work_kj_kg=cp_kj_kgk*rise/efficiency)


@tool("thermal.counterflow_area", "Size ideal counterflow heat exchanger area using log-mean end temperature differences.",
      {"hot_in": 90, "hot_out": 60, "cold_in": 20, "cold_out": 50, "duty_kw": 40, "u_w_m2k": 500},
      {"lmtd_k": 40, "area_m2": 2})
def counterflow_area(hot_in: float, hot_out: float, cold_in: float, cold_out: float, duty_kw: float, u_w_m2k: float):
    _positive(duty_kw, u_w_m2k)
    a, b = hot_in-cold_out, hot_out-cold_in
    require(hot_in >= hot_out and cold_out >= cold_in >= -273.15 and min(a, b) > 0,
            "Require a positive temperature approach at each end")
    lo, hi = sorted((a, b))
    lmtd = lo if a == b else (hi-lo)/log1p((hi-lo)/lo)
    return dict(lmtd_k=lmtd, area_m2=duty_kw*1000/(u_w_m2k*lmtd))
