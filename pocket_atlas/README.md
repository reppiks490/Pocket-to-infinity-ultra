# Pocket to Infinity · Star Atlas

This independent companion includes 8,506 records from the public Pocket to Infinity 0.11.0 catalog. The original catalog is at https://pocket-to-infinity.orange-cake-1541.chatgpt.site/api/galaxy.

## Open the atlas

Open dist/Pocket-Atlas.html directly in a current browser. It includes the data, code, styles, fonts and artwork. Hosting dist as static files provides the same features.

- Galaxy shows the full catalog. Select By topic to explore related tools. Use the type filter to find the 151 catalog entries supported in the browser. Ctrl or Command + K opens global search.
- Missions combines interactive earthquake, solar, lunar, flight, climate and audio tools. Use in Studio transfers the current data selection.
- Repo lab contains 150 curated, non-archived GitHub projects across 10 engineering domains. Each entry is pinned to the exact default-branch commit inspected for this edition. All 150 are marked **Setup required** until that project's own source is actually invoked. README snippets and Codespaces are setup references, not execution evidence.
- Studio offers 12 example projects and a builder. Select a step to edit it. The link icon connects a field to an earlier output. Add tool suggests compatible next steps. Imported CSV files must fit the 32 KB calculator input limit. Projects have a maximum of 32 steps.
- Save stores a project in the current browser. Export a project as JSON to transfer it between devices or between the hosted and standalone versions, then use Import on the Studio home page. An exported HTML report contains the results for the current inputs. Check any included data before sharing.
- Bookmarks stay on this device. The catalog, calculator examples, and map export are available in Downloads. The 6 tours cover 25 stops.

## Execution and data

There are 78 catalog calculations on device plus 14 Studio tools. Another 73 public lookups can request live data on demand from fixed provider endpoints. They ship with dated, read-only examples. The other 29 catalog queries need a Pocket host. External services, applications, models, downloads and provider grants are separate. Studio can prepare instructions for a host and accept pasted results. It never executes catalog instructions or downloaded model code.

Public queries use anonymous HTTPS requests and depend on provider availability, limits and browser policies. The earthquake and solar missions support refresh from USGS and NOAA. There are no visitor analytics, account secrets or server-side project records. Imported audio is processed on device. Draft input may persist in session storage. An explicitly saved project is kept in local storage. Storage can be disabled or isolated for local files.

## Repository Run Deck

The 150 Repository Execution Analysis records include a canonical GitHub repository, default branch, captured HEAD commit, README link, repository size, and setup or test snippets when the README states them. The exact commit can be checked out in a Codespace with the displayed git fetch and detached-switch command. Codespaces requires a GitHub account and available compute. The atlas does not execute remote repositories inside its static browser page. Hardware accelerators, Docker, cluster permissions, provider credentials, and project-specific setup may be needed for an individual run. The displayed README snippets are source notes, not claims that every upstream project was built in this atlas.

## Portable execution

The `execution/` folder contains a name-addressed adapter and MCP stdio server backed by the user-supplied Pocket v0.20.0/v23 source. It binds 549 routes (341 local and 208 public-read); the default CLI denies public reads, while the MCP server enables five bounded no-key GitHub/Hugging Face metadata routes. The source requires Python 3.10+ and no third-party packages. This source identifies 549 routes, not the 604 in the earlier v24 description. Verification receipts record 203 local success cases, 203 invalid-input refusals, four multi-step workflows, and a live no-key GitHub check of the pinned LangGraph commit. Receipts and per-repository status are evidence-based; the 150 GitHub codebases remain setup-required.

The portable Pocket bundle removes Site and storage identifiers from the source configuration and hosted evidence. `execution/SOURCE_PIN.json` records the original and portable checksums and each field changed for export. The supplied Pocket archive includes no license or notice file. The 150 repository audits link to upstream source at pinned revisions.

## Source and build

Edit the files in dist, then run `node src/assemble.mjs` using Node 20 or newer. The build produces the self-contained offline edition, runs calculator examples, validates tour stops, checks bundled provider examples, executes the Studio recipes after a project round trip and evaluates all six mission transfers. The generated dist/Pocket-Atlas.html is not the editable source.

Optional asset maintenance includes src/worlds.cpp (procedural sprites), src/cover.mjs (uses sharp to bake the initial rendered Earth), src/snapshot.py (mission data) and src/providers-snapshot.mjs (external metadata). Regenerate responsibly and review attribution and dates before replacing snapshots. Catalog IDs correspond to the original one-based row numbers.

## Credits

Earth day, lights, clouds and water mask use three.js example textures. See dist/assets/three-license.txt. Lunar imagery is from NASA Scientific Visualization Studio, https://svs.gsfc.nasa.gov/4720/. Archived NASA SDO AIA images at 171 and 304 Å are from 28 December 2026. NASA Image and Video Library thumbnails correspond to the 16 records in the Andromeda sample. Open each record for its source information. The space backgrounds and mission thumbnails were generated for the atlas. Inter and Manrope licenses are included in dist/assets.

Earthquake data is from the USGS earthquake feed. Geomagnetic indices are from NOAA SWPC. Temperature anomalies use NASA GISTEMP v4. Carbon dioxide comes from NOAA GML and Scripps. Airport records are from OurAirports. Exact source URLs are in dist/observations.js and src/snapshot.py. Public lookup responses include the source URLs in dist/provider-samples.js. These observations and models are educational. Use official sources for safety decisions and operational planning.
