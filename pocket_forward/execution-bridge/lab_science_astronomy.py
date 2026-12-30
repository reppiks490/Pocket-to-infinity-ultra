"""Celestial coordinate and observing calculations. Isolated models, no live ephemerides."""

from datetime import datetime, timezone
from math import acos, asin, atan2, cos, degrees, fsum, pi, radians, sin, sqrt, tau

from lab_core import require, tool


def _positive(*values):
    require(min(values) > 0, "Use positive physical parameters")


def _clamp(x):
    return max(-1, min(1, x))


@tool("astronomy.sidereal_time", "Approximate local mean sidereal hours and Julian date from ISO time with UTC offset and degrees east.",
      {"timestamp": "2000-01-01T12:00:00Z", "longitude_deg": 0},
      {"julian_date": 2451545, "local_hours": 18.697374558})
def sidereal_time(timestamp: str, longitude_deg: float):
    require(abs(longitude_deg) <= 180, "Longitude must be within +/-180 degrees")
    try:
        when = datetime.fromisoformat(timestamp.removesuffix("Z")+("+00:00" if timestamp.endswith("Z") else ""))
    except ValueError:
        require(False, "Use an ISO timestamp with Z or a numeric offset")
    require(when.tzinfo and 1800 <= when.year <= 2200, "Use an explicit UTC offset and year from 1800 to 2200")
    d = (when-datetime(2000, 1, 1, 12, tzinfo=timezone.utc)).total_seconds()/86400
    t = d/36525
    angle = 280.46061837+360.98564736629*d+0.000387933*t*t-t**3/38710000
    return dict(julian_date=2451545+d, greenwich_hours=(angle % 360)/15, local_hours=((angle+longitude_deg) % 360)/15)


@tool("astronomy.horizontal", "Convert right ascension hours and declination degrees to altitude and azimuth east of north.",
      {"ra_hours": 4, "dec_deg": 0, "latitude_deg": 30, "sidereal_hours": 4},
      {"altitude_deg": 60, "azimuth_deg": 180})
def horizontal(ra_hours: float, dec_deg: float, latitude_deg: float, sidereal_hours: float):
    require(0 <= ra_hours < 24 and 0 <= sidereal_hours < 24 and max(abs(dec_deg), abs(latitude_deg)) <= 90,
            "Use angles within 90 degrees and hours in [0,24)")
    h, d, p = radians((sidereal_hours-ra_hours)*15), radians(dec_deg), radians(latitude_deg)
    up = sin(d)*sin(p)+cos(d)*cos(p)*cos(h)
    east, north = -cos(d)*sin(h), sin(d)*cos(p)-cos(d)*sin(p)*cos(h)
    az = degrees(atan2(east, north)) % 360 if east*east+north*north > 1e-24 else None
    return dict(altitude_deg=degrees(asin(_clamp(up))), azimuth_deg=az)


@tool("astronomy.visibility", "Sidereal hours per day above an altitude limit for fixed declination and observer latitude.",
      {"latitude_deg": 0, "dec_deg": 0, "minimum_deg": 30},
      {"hours": 8, "peak_altitude_deg": 90, "status": "partial"})
def visibility(latitude_deg: float, dec_deg: float, minimum_deg: float = 0):
    require(max(abs(latitude_deg), abs(dec_deg), abs(minimum_deg)) <= 90, "Use angles between -90 and 90 degrees")
    peak = 90-abs(latitude_deg-dec_deg)
    trough = abs(latitude_deg+dec_deg)-90
    if minimum_deg < trough:
        hours = 24
    elif minimum_deg >= peak:
        hours = 0
    else:
        p, d = radians(latitude_deg), radians(dec_deg)
        ratio = (sin(radians(minimum_deg))-sin(p)*sin(d))/(cos(p)*cos(d))
        hours = 24*acos(_clamp(ratio))/pi
    return dict(hours=hours, peak_altitude_deg=peak, status="always" if hours == 24 else "never" if hours == 0 else "partial")


@tool("astronomy.galactic", "Transform ICRS right ascension and declination degrees to Galactic longitude and latitude.",
      {"ra_deg": 0, "dec_deg": 0}, {"longitude_deg": 96.33727234341765, "latitude_deg": -60.188553267593726})
def galactic(ra_deg: float, dec_deg: float):
    require(0 <= ra_deg < 360 and abs(dec_deg) <= 90, "Use RA in [0,360) degrees and declination within 90 degrees")
    a, d = radians(ra_deg), radians(dec_deg)
    p = [cos(d)*cos(a), cos(d)*sin(a), sin(d)]
    matrix = [
        [-0.0548755604162154, -0.8734370902348850, -0.4838350155487132],
        [0.4941094278755837, -0.4448296299600112, 0.7469822444972189],
        [-0.8676661490190047, -0.1980763734312015, 0.4559837761750669],
    ]
    x, y, z = [fsum(u*v for u, v in zip(p, row)) for row in matrix]
    return dict(longitude_deg=degrees(atan2(y, x)) % 360, latitude_deg=degrees(asin(_clamp(z))))


@tool("astronomy.kepler_orbit", "Solve elliptic Kepler equation from mean anomaly degrees, eccentricity and semimajor axis in AU.",
      {"mean_deg": 180, "eccentricity": 0.5, "semimajor_au": 2}, {"true_deg": 180, "radius_au": 3})
def kepler_orbit(mean_deg: float, eccentricity: float, semimajor_au: float):
    e = eccentricity
    require(0 <= e < 1 and semimajor_au > 0, "Use 0 <= eccentricity < 1 and positive axis")
    m = radians(mean_deg % 360)
    # E - e sin E is monotone for all bound orbits.
    lo, hi = 0, tau
    for _ in range(80):
        mid = (lo+hi)/2
        if mid-e*sin(mid) < m:
            lo = mid
        else:
            hi = mid
    anomaly = 0 if m == 0 else (lo+hi)/2
    true = atan2(sqrt(1-e*e)*sin(anomaly), cos(anomaly)-e)
    return dict(eccentric_deg=degrees(anomaly), true_deg=degrees(true) % 360, radius_au=semimajor_au*(1-e*cos(anomaly)))


@tool("astronomy.distance_modulus", "Infer stellar distance in parsecs and parallax in milliarcseconds with extinction correction.",
      {"apparent": 11, "absolute": 5, "extinction": 1}, {"parsecs": 100, "parallax_mas": 10})
def distance_modulus(apparent: float, absolute: float, extinction: float = 0):
    dm = apparent-absolute-extinction
    require(extinction >= 0 and abs(dm) <= 200, "Use nonnegative extinction and a physical magnitude difference")
    d = 10**(1+dm/5)
    return dict(modulus=dm, parsecs=d, parallax_mas=1000/d)


@tool("astronomy.doppler_shift", "Spectral redshift and special-relativistic radial speed from rest and observed wavelengths in nm.",
      {"rest_nm": 400, "observed_nm": 500}, {"redshift": 0.25, "beta": 9/41})
def doppler_shift(rest_nm: float, observed_nm: float):
    _positive(rest_nm, observed_nm)
    ratio = observed_nm/rest_nm
    beta = (observed_nm-rest_nm)*(observed_nm+rest_nm)/(observed_nm**2+rest_nm**2)
    return dict(redshift=ratio-1, beta=beta, velocity_km_s=299792.458*beta)


@tool("astronomy.blackbody_star", "Bolometric stellar luminosity in solar units and Wien peak wavelength from radius and temperature.",
      {"radius_solar": 2, "kelvin": 5772}, {"luminosity_solar": 4, "peak_nm": 502.03949324324327})
def blackbody_star(radius_solar: float, kelvin: float):
    _positive(radius_solar, kelvin)
    return dict(luminosity_solar=radius_solar**2*(kelvin/5772)**4, peak_nm=2897771.955/kelvin)


@tool("astronomy.telescope", "Visual telescope magnification, exit pupil and approximate true sky field from eyepiece specifications.",
      {"aperture_mm": 100, "focal_mm": 1000, "eyepiece_mm": 20, "apparent_deg": 60},
      {"magnification": 50, "exit_pupil_mm": 2, "field_deg": 1.2})
def telescope(aperture_mm: float, focal_mm: float, eyepiece_mm: float, apparent_deg: float):
    _positive(aperture_mm, focal_mm, eyepiece_mm, apparent_deg)
    require(apparent_deg < 180, "Apparent field must be below 180 degrees")
    power = focal_mm/eyepiece_mm
    return dict(magnification=power, exit_pupil_mm=aperture_mm/power, field_deg=apparent_deg/power)


@tool("astronomy.transit", "Central transit depth and contact-to-contact duration in a circular orbit around a uniform star.",
      {"period_days": 3, "radius_ratio": 0.1, "axis_stellar_radii": 2.2},
      {"depth_ppm": 10000, "duration_hours": 12})
def transit(period_days: float, radius_ratio: float, axis_stellar_radii: float):
    require(period_days > 0 and 0 < radius_ratio < 1 and axis_stellar_radii > 1+radius_ratio,
            "Planet must be smaller than and separated from its star")
    angle = asin((1+radius_ratio)/axis_stellar_radii)
    return dict(depth_ppm=1e6*radius_ratio**2, duration_hours=24*period_days*angle/pi)


@tool("astronomy.binary_masses", "Dynamical stellar masses from relative semimajor axis in AU, orbital period in years and mass ratio.",
      {"axis_au": 4, "period_years": 4, "secondary_to_primary": 1/3},
      {"total_solar": 4, "primary_solar": 3, "secondary_solar": 1})
def binary_masses(axis_au: float, period_years: float, secondary_to_primary: float):
    _positive(axis_au, period_years, secondary_to_primary)
    total = axis_au**3/period_years**2
    primary = total/(1+secondary_to_primary)
    return dict(total_solar=total, primary_solar=primary, secondary_solar=primary*secondary_to_primary)


@tool("astronomy.planet_equilibrium", "Planetary effective temperature from stellar temperature, orbital separation in stellar radii and Bond albedo.",
      {"star_k": 6000, "axis_stellar_radii": 200, "albedo": 0},
      {"uniform_k": 300, "substellar_k": 424.26406871192853})
def planet_equilibrium(star_k: float, axis_stellar_radii: float, albedo: float):
    require(star_k > 0 and axis_stellar_radii > 1 and 0 <= albedo <= 1, "Check temperature, separation and Bond albedo")
    local = star_k*(1-albedo)**0.25/sqrt(axis_stellar_radii)
    return dict(uniform_k=local/sqrt(2), substellar_k=local)


@tool("astronomy.stellar_motion", "Tangential and space velocity from proper motion in mas/yr, parallax in mas and radial speed.",
      {"ra_cosdec": 30, "dec": 40, "parallax": 10, "radial_km_s": 0},
      {"tangential_km_s": 23.702352315, "total_mas_year": 50})
def stellar_motion(ra_cosdec: float, dec: float, parallax: float, radial_km_s: float):
    _positive(parallax)
    pm = sqrt(ra_cosdec**2+dec**2)
    transverse = 4.740470463*pm/parallax
    return dict(total_mas_year=pm, tangential_km_s=transverse, speed_km_s=sqrt(transverse**2+radial_km_s**2))


@tool("astronomy.star_trail", "Estimate apparent star trail length in pixels and exposure limit for a fixed camera at given declination.",
      {"focal_mm": 200, "pixel_um": 5, "dec_deg": 0, "seconds": 1}, {"plate_scale_arcsec": 5.156620156177409})
def star_trail(focal_mm: float, pixel_um: float, dec_deg: float, seconds: float):
    _positive(focal_mm, pixel_um, seconds)
    require(abs(dec_deg) <= 90, "Declination must be within 90 degrees")
    scale = degrees(pixel_um/focal_mm/1000)*3600
    rate = 360*3600/86164.0905*cos(radians(dec_deg)) if abs(dec_deg) < 90 else 0
    return dict(plate_scale_arcsec=scale, trail_pixels=seconds*rate/scale, one_pixel_s=scale/rate if rate else None)
