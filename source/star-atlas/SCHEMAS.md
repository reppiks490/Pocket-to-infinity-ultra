# Data schemas

All data examples are UTF-8 JSON. Records are treated as data and never evaluated as code.

## Pocket catalog (`dist/catalog.json`)

The top-level record contains `edition`, `counts`, `fields`, and `rows`. The catalog is an 8,506 row snapshot of Pocket 0.11.0. Each row is a positional array. `kind`, `name`, `description`, `origin`, `route_or_input`, `requirements`, `license`, `url`, `revision`, and `status`, in that order. The first five positions are used in the browser. A calculator row provides its example input object at index 4.

## Calculation examples (`dist/calculation-examples.json`)

Each record has `record` (catalog ID), `name`, `route`, `input`, and `result`. Input and result keys vary with the calculation. Treat the route’s matching `catalog.rows` entry as its input schema and the example as a concrete valid instance.

## Public lookups (`dist/provider-samples.js`)

`PROVIDER_SAMPLES` contains an ISO `date` and an `examples` object keyed by route. Each example has `url` and `data`. The result shapes vary by provider, so do not assume that every lookup yields a table. Tabular results commonly use `rows`, with additional convenience arrays such as `years`, `values`, `magnitudes`, or `downloads`. Each live request is restricted to the HTTPS endpoint in `dist/providers.js`; requests are anonymous and read only.

## Mission observations (`dist/observations.js`)

`OBS.sources` maps dataset names to public sources. `OBS.quakes` is `{asof,events}`. Each event is `[id,place,time_ms,latitude,longitude,depth_km,magnitude]`. `OBS.kp` is a list of `[time_ms,Kp]`. `OBS.climate` contains `[year,temperature_anomaly_C,co2_ppm]`. `OBS.airports` contains `[iata,municipality,country,latitude,longitude,name]`.

Mission-specific records passed into Studio are plain JSON rows and include descriptive source text. Earthquake rows contain `time`, `magnitude`, `depth_km`, `lat`, `lon`, and `place`. Solar rows contain `time`, `kp`, and `hours`. Climate rows contain `year`, `temperature_C`, and `co2_ppm`. Flight rows contain `km`, `latitude`, `longitude`, and `minutes`. Lunar rows contain `date`, `day`, `illumination_pct`, and `phase_deg`. Signal rows contain `frequency_Hz` and `amplitude`.

## Studio project (`Pocket Studio`)

A project has `{format,version,name,key,nodes}`. Format is `Pocket Studio`, version is `1`. Each node has `{id,tool,values,links}`. Node IDs are stable step identifiers such as `s1`. `tool` matches a local or public route, or a Studio transform such as `mix.data`. `values` contains ordinary editable JSON inputs. Each connected `links` value points to an earlier node with `{node,path,column?,input?}`. Paths are arrays of own object keys. `column` selects a table column. When `input` is true, the connection reads the source node’s resolved inputs.

Studio data and provider results stay in the browser unless the user explicitly runs a public lookup. Saved projects live only in browser local storage and are not part of this source export.
