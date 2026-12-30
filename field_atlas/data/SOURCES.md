# Field Atlas reference data

The browser edition and CLI work from the same three local data files. A record is a fact for lookup or computation. It does not count as a tool. Treat names as text, including aliases supplied by contributors.

## Places and region names

© GeoNames contributors, [GeoNames](https://www.geonames.org/), [Creative Commons Attribution 4.0](https://creativecommons.org/licenses/by/4.0/). See the [data readme](https://download.geonames.org/export/dump/readme.txt). Retrieved 2026-12-30 UTC. The source files change daily.

- [cities15000.zip](https://download.geonames.org/export/dump/cities15000.zip)
- [admin1CodesASCII.txt](https://download.geonames.org/export/dump/admin1CodesASCII.txt)
- [countryInfo.txt](https://download.geonames.org/export/dump/countryInfo.txt)

The derivative index keeps 34,299 of 34,322 rows. It omits 22 rows marked PPLH, PPLQ or PPLW and a duplicate placeholder. It rounds coordinates to integer hundred-thousandths of a degree and sorts by reported population with GeoNames ID as tie breaker. Rows include a primary name, country code, region code, latitude and longitude, a time-zone index, population, feature code, optional transliteration and a bounded multilingual alias sample. Population dates and boundary definitions vary. Nearest matches refer to this particular set of populated places, which includes districts and capitals and omits many smaller communities. Coordinates are representative points. Time-zone rules come from the host's Intl implementation.

Country entries contain GeoNames name, capital, continent, currency code, language tags, neighbor codes, and ISO alpha-3. Codes are dataset identifiers. Administrative and political descriptions follow the source.

## Land and lakes

Made with [Natural Earth](https://www.naturalearthdata.com/), [public domain](https://www.naturalearthdata.com/about/terms-of-use/). Source [land 4.1.0](https://naturalearth.s3.amazonaws.com/110m_physical/ne_110m_land.zip) and [lakes 5.0.0](https://naturalearth.s3.amazonaws.com/110m_physical/ne_110m_lakes.zip) at 1 to 110 million. Save as land.zip and lakes.zip for conversion. Polygon rings were converted to decimal longitude, latitude and rounded to four places for background illustration. The geometry is too coarse for navigation, land classification or border decisions.

## Sky

Star names and data courtesy of the International Astronomical Union Division C Working Group on Star Names, [IAU Catalog of Star Names](https://www.iau.org/public/themes/naming_stars/), [table dated 2022-04-04](https://www.pas.rochester.edu/~emamajek/WGSN/IAU-CSN.txt). The table header grants Creative Commons Attribution use with credit to the IAU. Save as iau-facts.txt. The derivative keeps 451 records with ASCII and diacritic names, constellation code, J2000 right ascension and declination in degrees, reported magnitude and passband where available, and designation. Magnitudes in different bands are not interchangeable.

Numerical orbital elements and rates from [JPL Solar System Dynamics, Approximate Positions of the Planets, Table 1](https://ssd.jpl.nasa.gov/planets/approx_pos.html), NASA/JPL-Caltech. Save as jpl-table.html. Only numerical values were transcribed into the data. The calculations are implemented locally by Pocket. The Earth-Moon barycenter is used as an approximation to Earth. No claim of endorsement or high-precision astrometry.

## Independent sky comparison

The test-only numerical observations in tests/horizons.json come from [NASA/JPL Horizons](https://ssd-api.jpl.nasa.gov/doc/horizons.html), queried 2026-12-30 UTC. Each target has 19 rows of UTC time, azimuth east of north in degrees and airless elevation in degrees. The observer is Greenwich at geodetic longitude 0°, latitude 51.4779° N, height 0 km. These are numeric reference facts, never inputs to the ephemeris. They test a sample at one location, not a guarantee for other dates or locations.

To compare a new export, select the OBSERVER table on coord@399 with COORD_TYPE=GEODETIC and SITE_COORD=0,51.4779,0. Use 2024-01-01 00:00 UTC through 2027-01-03 00:00 UTC, STEP_SIZE=61d, QUANTITIES=4, APPARENT=AIRLESS, ANG_FORMAT=DEG and CSV_FORMAT=YES. Target IDs are 10, 301, 199, 299, 499, 599, 699, 799 and 899 for the Sun, Moon and planets excluding Earth, in solar order. Retain only the UTC date and two numeric angles.

For the ten crossing checks in tests/sky.test.mjs the same service was used with SITE_COORD=-74.006,40.7128,0 for New York. Sample the Sun and Moon every five minutes from 2026-06-21 04:00 UTC through 2026-06-22 04:00 UTC. Linearly interpolate the crossing times from the two samples bracketing each threshold. The ten derived UTC times in the test are rounded to seconds.

## Observatory data license and reproducibility

The separate derivative database `bundle/observatory.json` is distributed under [Creative Commons Attribution-ShareAlike 4.0 International](https://creativecommons.org/licenses/by-sa/4.0/). Its [license text](CC-BY-SA-4.0.txt) is included. Keep this credit, the changes and the same license with redistributed adaptations. The license applies to the adapted data. The individual catalog totals overlap the named-star list.

* [HYG Database 4.1](https://github.com/astronexus/HYG-Database/tree/c7f7f883fe678cc7680169a50ccd7dcc49b060ce/hyg/CURRENT) by David Nash, Astronexus. [Source CSV](https://raw.githubusercontent.com/astronexus/HYG-Database/c7f7f883fe678cc7680169a50ccd7dcc49b060ce/hyg/CURRENT/hygdata_v41.csv). Includes the Hipparcos, Yale Bright Star and Gliese catalogs. We kept 8,920 non-solar rows of apparent visual magnitude 6.5 or brighter. Right ascension is converted from hours to degrees. Distances at the upstream sentinel of 100,000 parsecs or higher are missing. Distances have observational uncertainty. Stored fields are HYG id, HIP id, HR id, Bayer/Flamsteed label, catalog name, constellation, RA and declination in J2000 degrees, magnitude, color index, spectral type, parsecs, and proper motions in milliarcseconds per year.
* [OpenNGC](https://github.com/mattiaverga/OpenNGC/tree/d839b002484f4de9b3c3ead060df2bf12bc1e072/database_files) by Mattia Verga, DOI [10.21938/y.1ejWUD_MQ6b_eDFoVbbw](https://doi.org/10.21938/y.1ejWUD_MQ6b_eDFoVbbw). Use both NGC.csv and addendum.csv. Its [source acknowledgements](https://github.com/mattiaverga/OpenNGC/blob/d839b002484f4de9b3c3ead060df2bf12bc1e072/README.md) include NASA/IPAC NED, HyperLEDA, SIMBAD, HEASARC and Harold Corwin. The 12,164 retained rows omit records marked duplicate or nonexistent, and omit stars, double stars and other classifications unless associated with a Messier number. M102 is marked as a disputed duplicate by the source. We index 109 distinct Messier numbers. Stored fields are identifier without zero padding, Messier number, type, constellation, J2000 RA and declination in degrees, V and B magnitudes, major and minor axes in arcminutes, position angle east of north, and common names. Nulls represent missing measurements.

Retrieved 2026-12-30 UTC. To reproduce with the three pinned CSVs in a separate folder, run `python3 -I -B field_atlas/data/prepare_observatory.py INPUTS field_atlas/data/bundle/observatory.json --check`. The converter verifies each SHA-256 before reading any rows. It uses Python 3.11+ and no network.

## Seasonal events and direct solar radiation

The seasonal time estimates apply Jean Meeus, *Astronomical Algorithms*, chapter 27, table 27.B and the periodic correction in 27.C. The implementation uses the same fixed TT minus UTC assumption as the position engine. For an independent check, tests/seasons.json contains numerical samples from [JPL Horizons](https://ssd.jpl.nasa.gov/api/horizons.api), retrieved 2026-12-30 UTC. Each row gives the first UTC time, two apparent geocentric ecliptic longitudes three hours apart and the target longitude. March uses an unwrapped 360° crossing. The test interpolates between the values. To reproduce, select COMMAND=10, CENTER=500@399, EPHEM_TYPE=OBSERVER, QUANTITIES=31, STEP_SIZE=3h, ANG_FORMAT=DEG and CSV_FORMAT=YES for the days surrounding the four events in 2000, 2026 and 2049.

The solar surface calculation uses the conventional mean total solar irradiance of 1,361 W/m² at 1 au, scaled by inverse squared distance. It integrates the positive incidence on the chosen surface while the solar center is above the geometric horizon. The model omits the atmosphere, scattered light, local obstructions, orientation changes and conversion losses. It cannot predict usable panel generation. Each bucket covers one elapsed hour or the last fraction of an hour on the selected local day.

The paper dial uses hour lines for a polar style on a horizontal plane. Print at 100% and check the scale. Align the noon line to the local true pole. The civil clock can run ahead or behind apparent solar time. The conversion uses your device’s time zone data. A model for low or very high latitudes would require a different paper pattern, so this template covers 12° to 78° absolute latitude.

## Calculation scope

The sky engine implements geometric rotations, a truncated lunar series and precession formulas using the conventional elements described in Jean Meeus, *Astronomical Algorithms*, chapters 21, 25 and 47. Planet positions solve Kepler's equation from JPL Table 1 and apply one light-time iteration. Earth is approximated by the Earth-Moon barycenter. The sidereal rotation uses UTC as UT1 and assumes a fixed 69.184 seconds between TT and UTC for the orbital calculation. Star coordinates include precession and omit proper motion. There is no local weather, horizon mask, obstruction, light pollution or atmospheric model.

Azimuth increases clockwise from true north. Airless topocentric center altitudes include ellipsoidal observer parallax. Solar and lunar crossings use conventional fixed center thresholds (−0.833° and −0.83° respectively). Actual refraction, lunar diameter, height and terrain shift these times. Local nights run noon to noon. A labelled light or observing window is a geometric planning interval. Avoid direct solar viewing. Do not rely on this tool for navigation or safety-critical operations.

## Reproduction

The optional Pocket Field input ZIP preserves the original GeoNames, IAU, Natural Earth, HYG and OpenNGC data files with the credits above. Its `jpl-elements.json` retains only the numerical Table 1 elements and rates from NASA/JPL-Caltech. The converter accepts this pinned numerical file or the original pinned JPL HTML. Both paths produce identical sky data. The input kit includes both converters, source credits and the observatory database license. Extraction and conversion require no service or package installation.

The processed data is included for offline use. To reproduce it from matching archived editions, run `python3 -I -B field_atlas/data/convert.py SOURCE_DIR NEW_DIR`. The converter verifies all input hashes in its PINS table and never fetches or executes source files. For a deliberate data refresh, review upstream changes and attribution before updating the pins. Check the generated files against the table below.

| File | SHA-256 |
| --- | --- |
| places.json | 0b8f921aed57f31677a8b98fb7b5784e96acdbdc89c16be19e7917ac308e6a8d |
| earth.json | b59202cf64f731e281df65ce989d71f3fc380acac8dcdb26ce5cfaa0a848df3f |
| sky.json | d22728b02cf5bccb67918d2c549d8d449636039cb7d28696e9e336ddf9bdca86 |
