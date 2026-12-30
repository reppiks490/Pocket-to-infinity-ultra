/* First-party build entrypoint. No requests, installs or project discovery. */
import {loadAtlas,loadData} from '../field_atlas/runtime.mjs';
import {surfaceData,basis,paintGlobe} from '../field_atlas/lib/globe.mjs';
import {subsolar} from '../field_atlas/lib/sky.mjs';
const api=loadAtlas(), data=loadData();
const size=560, image=new Uint8ClampedArray(size*size*4);
paintGlobe(surfaceData(data.earth,data.places.cities),basis({lat:35,lon:19}),
  subsolar(Date.UTC(2026,5,21,19,15)),size,image);
process.stdout.write(JSON.stringify({tools:api.list().map(t=>api.get(t.name)),earth:Buffer.from(image).toString('base64'),size}));
