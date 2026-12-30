/* Small, shared subset of JSON Schema. The same definitions drive validation, UI and MCP. */
export const VERSION = '1.0.0';
export const D = Math.PI / 180;
export const R = 6371.0088;
export const DAY = 86400000;
export const HOUR = 3600000;
export const MIN = 60000;
export const mod = (x, n = 360) => ((x % n) + n) % n;
export const wrap = x => mod(x + 180) - 180;
export const clamp = (x, low = -1, high = 1) => Math.min(high, Math.max(low, x));
export const round = (x, n = 4) => Math.round(x * 10 ** n) / 10 ** n + 0;
export const fold = s => s.normalize('NFKD').toLowerCase().replace(/\p{M}/gu, '').replace(/[ß]/g, 'ss')
  .replace(/ø/g, 'o').replace(/ł/g, 'l').replace(/đ/g, 'd').replace(/æ/g, 'ae').replace(/œ/g, 'oe')
  .replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
export const pad = n => String(n).padStart(2, '0');
export const iso = ms => new Date(Math.round(ms / 1000) * 1000).toISOString().slice(0,19) + 'Z';
export const esc = s => String(s).replace(/[<>&"']/g, c => ({'<':'&lt;', '>':'&gt;', '&':'&amp;', '"':'&quot;', "'":'&#39;'})[c]);
export const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
export const plain = v => v !== null && typeof v === 'object' && !Array.isArray(v) &&
  (Object.getPrototypeOf(v) === Object.prototype || Object.getPrototypeOf(v) === null);

export class Fault extends Error {
  constructor(code, message, details = {}) {
    super(message);
    this.code = code;
    this.details = details;
  }
  json() { return {code: this.code, message: this.message, ...this.details}; }
}
export function demand(ok, code, message, details) {
  if (!ok) throw new Fault(code, message, details);
}

export function checkTree(root, max = 30000, allowMultiline = false, textBudget = 4001024) {
  let nodes = 0, chars = 0;
  const walk = (v, level) => {
    demand(++nodes <= max && level <= 18, 'BOUNDS', 'Use a smaller request with fewer nesting levels.');
    const t = typeof v;
    if (v === null || t === 'boolean') return;
    if (t === 'number') {
      demand(Number.isFinite(v), 'NONFINITE', 'Numbers must be finite.');
      return;
    }
    if (t === 'string') {
      demand((chars+=v.length)<=textBudget,'BOUNDS','Expanded text exceeds the size limit. Select fewer fields.');
      const bad = allowMultiline ? /[\0-\x08\v\f\x0e-\x1f\x7f]|\p{Cs}/u : /[\0-\x1f\x7f]|\p{Cs}/u;
      demand(!bad.test(v), 'TEXT', 'Remove control characters or invalid Unicode.');
      return;
    }
    demand(plain(v) || Array.isArray(v), 'TYPE', 'Use JSON objects and arrays.');
    for (const [k, item] of Object.entries(v)) {
      demand(!['__proto__','constructor','prototype'].includes(k) && k.length <= 128 &&
        !/[\0-\x1f\x7f]|\p{Cs}/u.test(k), 'FIELD', 'Invalid field name.');
      walk(item, level + 1);
    }
  };
  walk(root,0);
}

export const S = {
  text: (maxLength = 120, description = '') => ({type:'string', minLength:1, maxLength, description}),
  num: (minimum,maximum,description = '') => ({type:'number',minimum,maximum,description}),
  int: (minimum,maximum,description = '') => ({type:'integer',minimum,maximum,description}),
  bool: (description = '') => ({type:'boolean',description}),
  pick: (...values) => ({type:'string', enum:values}),
  list: (items,minItems,maxItems,description = '') => ({type:'array',items,minItems,maxItems,description}),
  one: (...anyOf) => ({anyOf}),
  obj: (req = {}, opt = {}, description = '') => ({type:'object', required:Object.keys(req),
    properties:{...req,...opt}, additionalProperties:false,description})
};

export function validate(schema, v, path = 'input') {
  const refuse = message => { throw new Fault('INPUT', path + ' ' + message, {field:path}); };
  if (schema.anyOf) {
    for (const choice of schema.anyOf) {
      try { validate(choice, v, path); return; }
      catch (e) { if (!(e instanceof Fault)) throw e; }
    }
    refuse('does not match a permitted format. Check the example.');
  }
  if (schema.type === 'object') {
    if (!plain(v)) refuse('must be an object.');
    for (const k of schema.required || []) if (!own(v,k)) refuse('needs ' + k + '.');
    for (const k of Object.keys(v)) {
      if (!own(schema.properties||{},k)) {
        if (schema.additionalProperties === false) refuse('contains an unknown field.');
      } else validate(schema.properties[k],v[k],path+'.'+k);
    }
  } else if (schema.type === 'array') {
    if (!Array.isArray(v) || v.length < schema.minItems || v.length > schema.maxItems)
      refuse('needs between ' + schema.minItems + ' and ' + schema.maxItems + ' items.');
    if (schema.items) v.forEach((item,i) => validate(schema.items, item, path+'['+i+']'));
  } else if (schema.type === 'number' || schema.type === 'integer') {
    if (!Number.isFinite(v) || (schema.type === 'integer' && !Number.isSafeInteger(v))
      || v < schema.minimum || v > schema.maximum)
      refuse('must be a ' + schema.type + ' between ' + schema.minimum + ' and ' + schema.maximum + '.');
  } else if (schema.type === 'string') {
    if (typeof v !== 'string' || !v.trim() || [...v].length > schema.maxLength) refuse('needs nonempty, bounded text.');
    if (schema.enum && !schema.enum.includes(v)) refuse('must be one of ' + schema.enum.join(', ') + '.');
  } else if (schema.type === 'boolean' && typeof v !== 'boolean') refuse('must be true or false.');
  else if (schema.type === 'null' && v !== null) refuse('must be null.');
}

export const lat = S.num(-90,90,'Degrees north, negative south.');
export const lon = S.num(-180,180,'Degrees east, negative west.');
export const zone = S.text(80,'IANA time zone such as America/Los_Angeles.');
export const coords = S.obj({lat,lon},{name:S.text(96),zone},'Explicit coordinates. Supply zone for a local date.');
export const location = S.one(S.text(128,'Exact place. Add region and country for ambiguous names, e.g. Portland, OR, US.'),
  S.int(1,100000000,'GeoNames ID'), coords);
export const date = S.text(10,'Local calendar day YYYY-MM-DD from 2000 through 2049.');
export const instant = S.text(32,'ISO time with Z or explicit offset e.g. 2026-03-20T13:30:00Z.');
export const limit = S.int(1,50,'Maximum number to return.');
export const pathSpec = (lo = 2, hi = 128) => S.list(location,lo,hi,'Ordered places or waypoints.');
