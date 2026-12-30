"""Geometric optics, camera exposure and acoustic propagation."""

from math import asin, atan, cos, degrees, fsum, log10, log2, pi, radians, sin, sqrt, tau

from lab_core import require, tool


def _positive(*values):
    require(min(values) > 0, "Use positive physical dimensions and parameters")


@tool("optics.fresnel", "Snell refraction and Fresnel power reflectance at a nonabsorbing dielectric interface.",
      {"incident_deg": 0, "n1": 1, "n2": 1.5}, {"refracted_deg": 0, "reflectance": 0.04})
def fresnel(incident_deg: float, n1: float, n2: float):
    _positive(n1, n2)
    require(0 <= incident_deg < 90, "Use incidence from the normal in [0,90) degrees")
    angle = radians(incident_deg)
    ratio = n1*sin(angle)/n2
    if ratio > 1:
        return dict(total_internal=True, refracted_deg=None, reflectance=1, rs=1, rp=1)
    c, d = cos(angle), sqrt(1-ratio**2)
    rs = ((n1*c-n2*d)/(n1*c+n2*d))**2
    rp = ((n1*d-n2*c)/(n1*d+n2*c))**2
    return dict(total_internal=False, refracted_deg=degrees(asin(ratio)), reflectance=(rs+rp)/2, rs=rs, rp=rp)


@tool("optics.diffraction_grating", "Solve normal-incidence diffraction order angles for wavelengths in nm and lines per mm.",
      {"wavelength_nm": 500, "lines_mm": 1000, "orders": [-1, 0, 1, 3]},
      {"angles_deg": [-30, 0, 30, None]})
def diffraction_grating(wavelength_nm: float, lines_mm: float, orders: list[int]):
    _positive(wavelength_nm, lines_mm)
    require(orders, "Supply at least one diffraction order")
    ratio = wavelength_nm*lines_mm/1e6
    return dict(angles_deg=[degrees(asin(m*ratio)) if abs(m*ratio) <= 1 else None for m in orders])


@tool("optics.airy_disk", "Diffraction-limited first-dark-ring diameter on a sensor and incoherent spatial cutoff frequency.",
      {"wavelength_nm": 500, "f_number": 8, "pixel_um": 4},
      {"diameter_um": 9.76, "pixels": 2.44, "cutoff_lp_mm": 250})
def airy_disk(wavelength_nm: float, f_number: float, pixel_um: float):
    _positive(wavelength_nm, f_number, pixel_um)
    unit = wavelength_nm*f_number/1000
    return dict(diameter_um=2.44*unit, pixels=2.44*unit/pixel_um, cutoff_lp_mm=1000/unit)


@tool("optics.gaussian_beam", "Propagate an ideal Gaussian beam of given waist radius in mm to an axial distance in m.",
      {"waist_mm": 1, "wavelength_nm": 1000, "distance_m": 3.141592653589793},
      {"rayleigh_m": 3.141592653589793, "radius_mm": 1.4142135623730951})
def gaussian_beam(waist_mm: float, wavelength_nm: float, distance_m: float):
    _positive(waist_mm, wavelength_nm)
    rayleigh = pi*waist_mm**2*1000/wavelength_nm
    ratio = distance_m/rayleigh
    return dict(rayleigh_m=rayleigh, radius_mm=waist_mm*sqrt(1+ratio**2), gouy_deg=degrees(atan(ratio)),
                divergence_mrad=waist_mm/rayleigh)


@tool("optics.lens_pair", "Effective focal length and back focus of two separated thin lenses in air, in mm.",
      {"first_mm": 100, "second_mm": 100, "spacing_mm": 50},
      {"effective_mm": 200/3, "back_focus_mm": 100/3})
def lens_pair(first_mm: float, second_mm: float, spacing_mm: float):
    require(first_mm != 0 and second_mm != 0 and spacing_mm >= 0, "Use nonzero focal lengths and nonnegative spacing")
    den = first_mm+second_mm-spacing_mm
    if den == 0:
        return dict(afocal=True, effective_mm=None, angular_magnification=-first_mm/second_mm)
    f = first_mm*second_mm/den
    return dict(afocal=False, effective_mm=f, back_focus_mm=f*(1-spacing_mm/first_mm))


@tool("optics.fiber_acceptance", "Step-index fiber numerical aperture, acceptance half-angle and normalized frequency.",
      {"core_index": 1.5, "cladding_index": 1.44, "core_radius_um": 2, "wavelength_nm": 1000},
      {"numerical_aperture": 0.42, "single_mode": False})
def fiber_acceptance(core_index: float, cladding_index: float, core_radius_um: float, wavelength_nm: float):
    _positive(cladding_index, core_radius_um, wavelength_nm)
    require(core_index > cladding_index, "Core index must exceed cladding index")
    na = sqrt((core_index-cladding_index)*(core_index+cladding_index))
    v = tau*core_radius_um*1000*na/wavelength_nm
    return dict(numerical_aperture=na, half_angle_air_deg=degrees(asin(min(1, na))), v_number=v, single_mode=v < 2.405)


@tool("optics.exposure_match", "Match photographic exposure across aperture, ISO and added neutral density filter stops.",
      {"seconds": 0.01, "f_number": 4, "iso": 100, "new_f_number": 8, "new_iso": 200, "nd_stops": 3},
      {"new_seconds": 0.16, "change_stops": 4})
def exposure_match(seconds: float, f_number: float, iso: float, new_f_number: float, new_iso: float, nd_stops: float = 0):
    _positive(seconds, f_number, iso, new_f_number, new_iso)
    require(0 <= nd_stops <= 40, "Use zero to 40 attenuation stops")
    change = 2*log2(new_f_number/f_number)+log2(iso/new_iso)+nd_stops
    return dict(new_seconds=seconds*2**change, change_stops=change, ev100=log2(f_number**2/seconds*100/iso))


@tool("optics.sensor_snr", "Image sensor shot, dark current and read noise for summed exposures in electrons.",
      {"signal_e_s": 100, "dark_e_s": 3, "read_e": 3, "seconds": 1, "frames": 7},
      {"signal_e": 700, "noise_e": 28, "snr": 25})
def sensor_snr(signal_e_s: float, dark_e_s: float, read_e: float, seconds: float, frames: int):
    _positive(signal_e_s, seconds, frames)
    require(min(dark_e_s, read_e) >= 0, "Dark rate and read noise must be nonnegative")
    signal = signal_e_s*seconds*frames
    noise = sqrt(signal+frames*(dark_e_s*seconds+read_e**2))
    return dict(signal_e=signal, noise_e=noise, snr=signal/noise)


@tool("optics.polarizer_chain", "Malus law intensity after a sequence of ideal polarizers for initially unpolarized light.",
      {"intensity": 100, "angles_deg": [0, 45, 90]}, {"stages": [50, 25, 12.5], "transmission": 0.125})
def polarizer_chain(intensity: float, angles_deg: list[float]):
    require(intensity > 0 and angles_deg, "Positive intensity and at least one polarizer required")
    stages = [intensity/2]
    for a, b in zip(angles_deg, angles_deg[1:]):
        stages.append(stages[-1]*cos(radians((b-a) % 180))**2)
    return dict(stages=stages, transmission=stages[-1]/intensity)


@tool("optics.prism_index", "Infer prism refractive index at minimum deviation and propagate independent angle uncertainties.",
      {"apex_deg": 60, "deviation_deg": 30, "apex_sd_deg": 0.1, "deviation_sd_deg": 0.1},
      {"index": 1.4142135623730951})
def prism_index(apex_deg: float, deviation_deg: float, apex_sd_deg: float = 0, deviation_sd_deg: float = 0):
    require(apex_deg > 0 and deviation_deg >= 0 and apex_deg+deviation_deg < 180
            and min(apex_sd_deg, deviation_sd_deg) >= 0, "Check prism angles and nonnegative deviations")
    a, d = radians(apex_deg)/2, radians(deviation_deg)/2
    da = -sin(d)/(2*sin(a)**2)
    dd = cos(a+d)/(2*sin(a))
    return dict(index=sin(a+d)/sin(a), index_sd=sqrt((da*radians(apex_sd_deg))**2+(dd*radians(deviation_sd_deg))**2))


@tool("acoustic.room_modes", "Enumerate low-order acoustic eigenfrequencies of a rigid rectangular room in Hz.",
      {"length_m": 5, "width_m": 4, "height_m": 3, "max_hz": 45, "speed": 340},
      {"frequencies_hz": [34, 42.5], "indices": [[1, 0, 0], [0, 1, 0]]})
def room_modes(length_m: float, width_m: float, height_m: float, max_hz: float, speed: float = 343):
    _positive(length_m, width_m, height_m, max_hz, speed)
    lengths = [length_m, width_m, height_m]
    x, y, z = [int(2*max_hz*d/speed) for d in lengths]
    require((x+1)*(y+1)*(z+1) <= 50000, "Lower frequency limit to reduce candidate modes")
    modes = []
    for i in range(x+1):
        for j in range(y+1):
            for k in range(z+1):
                f = speed/2*sqrt((i/length_m)**2+(j/width_m)**2+(k/height_m)**2)
                if 0 < f <= max_hz:
                    modes.append((f, [i, j, k]))
                    require(len(modes) <= 512, "Lower frequency limit to return at most 512 modes")
    modes.sort()
    return dict(frequencies_hz=[m[0] for m in modes], indices=[m[1] for m in modes])


@tool("acoustic.helmholtz", "Ideal Helmholtz cavity resonance from neck area, effective neck length and enclosed volume in SI units.",
      {"neck_m2": 0.001, "effective_m": 0.1, "volume_m3": 0.01, "speed": 340},
      {"resonance_hz": 54.11268065124442})
def helmholtz(neck_m2: float, effective_m: float, volume_m3: float, speed: float = 343):
    _positive(neck_m2, effective_m, volume_m3, speed)
    return dict(resonance_hz=speed/tau*sqrt(neck_m2/(effective_m*volume_m3)))


@tool("acoustic.doppler", "Observed frequency for collinear motion through still air, with both approach speeds positive in m/s.",
      {"source_hz": 1000, "source_toward": 30, "observer_toward": 10, "speed": 330},
      {"observed_hz": 1133.3333333333333, "wavelength_m": 0.3})
def doppler(source_hz: float, source_toward: float, observer_toward: float, speed: float = 343):
    require(source_hz > 0 and max(abs(source_toward), abs(observer_toward)) < speed, "Use subsonic speeds and positive Hz")
    wavelength = (speed-source_toward)/source_hz
    return dict(observed_hz=(speed+observer_toward)/wavelength, wavelength_m=wavelength)


@tool("acoustic.leq", "Equivalent continuous sound level of consecutive [level dB, duration seconds] intervals.",
      {"intervals": [[60, 30], [70, 10]]}, {"leq_db": 65.11883360978874, "seconds": 40})
def leq(intervals: list[list[float]]):
    require(intervals and all(len(v) == 2 and -200 <= v[0] <= 300 and v[1] > 0 for v in intervals),
            "Use levels between -200 and 300 dB and positive durations")
    total = fsum(t for db, t in intervals)
    return dict(leq_db=10*log10(fsum(t*10**(db/10) for db, t in intervals)/total), seconds=total)


@tool("acoustic.partition_loss", "Composite transmission loss of a partition with different [area m2, transmission loss dB] elements.",
      {"parts": [[9, 40], [1, 20]]}, {"effective_db": 29.625735020593763})
def partition_loss(parts: list[list[float]]):
    require(parts and all(len(p) == 2 and p[0] > 0 and 0 <= p[1] <= 300 for p in parts),
            "Supply positive areas and losses between 0 and 300 dB")
    area = fsum(a for a, db in parts)
    flow = [a*10**(-db/10) for a, db in parts]
    power = fsum(flow)
    return dict(effective_db=-10*log10(power/area), transmitted_fractions=[v/power for v in flow])


@tool("acoustic.speaker_alignment", "Set delay compensation to align arrivals at a listening position from multiple speakers.",
      {"distances_m": [3.4, 5.1, 1.7], "sample_hz": 48000, "speed": 340},
      {"delay_ms": [5, 0, 10], "delay_samples": [240, 0, 480]})
def speaker_alignment(distances_m: list[float], sample_hz: float, speed: float = 343):
    require(len(distances_m) >= 2 and min(distances_m) >= 0 and min(speed, sample_hz) > 0,
            "Supply two or more nonnegative distances and positive sample and sound rates")
    furthest = max(distances_m)
    delays = [(furthest-d)/speed for d in distances_m]
    return dict(delay_ms=[1000*t for t in delays], delay_samples=[round(t*sample_hz) for t in delays])


@tool("acoustic.interference", "Coherent two-source pressure level from RMS pressures, phase offset and path difference.",
      {"first_pa": 1, "second_pa": 1, "hz": 340, "path_delta_m": 0.25, "speed": 340},
      {"pressure_pa": 1.4142135623730951, "spl_db": 96.98970004336019})
def interference(first_pa: float, second_pa: float, hz: float, path_delta_m: float,
                 phase_deg: float = 0, speed: float = 343):
    require(min(first_pa, second_pa) >= 0 and min(hz, speed) > 0, "Use nonnegative pressures and physical frequency and speed")
    phase = (phase_deg-360*hz*path_delta_m/speed) % 360
    pressure = sqrt((first_pa-second_pa)**2+4*first_pa*second_pa*cos(radians(phase)/2)**2)
    if first_pa == second_pa and phase == 180:
        pressure = 0
    return dict(pressure_pa=pressure, spl_db=20*log10(pressure/2e-5) if pressure else None)
