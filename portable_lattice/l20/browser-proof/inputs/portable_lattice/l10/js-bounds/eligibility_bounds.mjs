/* Independent, pure ECMAScript arithmetic bounds on supplied synthetic records.
 * No Node imports, network, filesystem, dynamic evaluation or dependency on Python.
 */
export const MAX_BYTES = 1048576;
export const MAX_RECORDS = 5000;
const REQUIRED = ["id", "eligibility", "invited", "response_status"];
const ELIGIBILITY = ["eligible", "ineligible", "unknown"];
const STATUSES = ["none", "partial", "complete", "excluded"];
const METRICS = [
  ["eligible_complete", false, ["complete"]],
  ["invited_eligible_complete", true, ["complete"]],
  ["eligible_nonexcluded_recorded_response", false, ["complete", "partial"]],
  ["invited_eligible_nonexcluded_recorded_response", true, ["complete", "partial"]],
];

function requireValid(ok) {
  if (!ok) throw new RangeError("Invalid bounded synthetic survey request.");
}
const own = (obj, key) => Object.prototype.hasOwnProperty.call(obj, key);
const isObject = obj => obj !== null && typeof obj === "object" && !Array.isArray(obj);

/* JSON.parse loses duplicate keys. This limited grammar retains exact duplicate
 * checks. The permitted input has no numbers at any level. Standard JSON
 * strings still use JSON.parse on one string token after lexical scanning.
 */
export function decodeRequest(text) {
  requireValid(typeof text === "string" && text.length <= MAX_BYTES &&
               new TextEncoder().encode(text).length <= MAX_BYTES);
  let cursor = 0;
  function white() {
    while (cursor < text.length && " \t\r\n".includes(text[cursor])) cursor++;
  }
  function string() {
    requireValid(text[cursor] === '"');
    const start = cursor++;
    while (cursor < text.length) {
      const ch = text[cursor++];
      if (ch === '"') return JSON.parse(text.slice(start, cursor));
      if (ch === "\\") {
        requireValid(cursor < text.length);
        cursor++;
      }
    }
    requireValid(false);
  }
  function value(depth) {
    requireValid(depth <= 16);
    white();
    const ch = text[cursor];
    if (ch === '"') return string();
    if (ch === "{") {
      const obj = Object.create(null);
      cursor++;
      white();
      if (text[cursor] === "}") { cursor++; return obj; }
      while (true) {
        white();
        const key = string();
        requireValid(!own(obj, key));
        white();
        requireValid(text[cursor++] === ":");
        obj[key] = value(depth + 1);
        white();
        if (text[cursor] === "}") { cursor++; return obj; }
        requireValid(text[cursor++] === ",");
      }
    }
    if (ch === "[") {
      const arr = [];
      cursor++;
      white();
      if (text[cursor] === "]") { cursor++; return arr; }
      while (true) {
        requireValid(arr.length < MAX_RECORDS);
        arr.push(value(depth + 1));
        white();
        if (text[cursor] === "]") { cursor++; return arr; }
        requireValid(text[cursor++] === ",");
      }
    }
    for (const [token, parsed] of [["true", true], ["false", false], ["null", null]]) {
      if (text.startsWith(token, cursor)) { cursor += token.length; return parsed; }
    }
    requireValid(false); // disallow numeric JSON values, like reviewed Python L10
  }
  const req = value(0);
  white();
  requireValid(cursor === text.length && isObject(req) &&
               Object.keys(req).length === 1 && own(req, "records"));
  return req;
}

function identifier(id) {
  requireValid(typeof id === "string" && id.length <= 128);
  // Exact Python str.strip whitespace set, not ECMAScript trim's different set.
  requireValid(!/^[\u0009-\u000D\u001C-\u0020\u0085\u00A0\u1680\u2000-\u200A\u2028\u2029\u202F\u205F\u3000]*$/u.test(id));
  for (const ch of id) {
    const cp = ch.codePointAt(0);
    requireValid(cp < 0xD800 || cp > 0xDFFF);
  }
  requireValid(new TextEncoder().encode(id).length <= 128);
  return id;
}

function tally(records) {
  requireValid(Array.isArray(records) && records.length <= MAX_RECORDS);
  const seen = new Set();
  const groups = Object.fromEntries(ELIGIBILITY.map(e => [e, {
    records: 0, invited: 0, invitedStatuses: Object.fromEntries(STATUSES.map(s => [s, 0])),
  }]));
  for (const record of records) {
    requireValid(isObject(record) && REQUIRED.every(k => own(record, k)) &&
      Object.keys(record).every(k => REQUIRED.includes(k) || k === "exclusion_reason"));
    const id = identifier(record.id);
    requireValid(!seen.has(id)); seen.add(id);
    const e = record.eligibility, invited = record.invited, s = record.response_status;
    requireValid(ELIGIBILITY.includes(e) && typeof invited === "boolean" && STATUSES.includes(s));
    requireValid(invited || s === "none");
    const reason = record.exclusion_reason;
    if (s === "excluded") {
      requireValid(typeof reason === "string" && /^[a-z][a-z0-9_]{0,63}$/u.exec(reason)?.[0] === reason);
    } else {
      requireValid(reason === undefined || reason === null);
    }
    const group = groups[e];
    group.records++;
    if (invited) { group.invited++; group.invitedStatuses[s]++; }
  }
  return groups;
}

function gcd(x, y) {
  while (y) { const next = x % y; x = y; y = next; }
  return x;
}
function fraction(n, d) {
  if (!d) return null;
  const divisor = gcd(n, d);
  return { numerator: n / divisor, denominator: d / divisor };
}
function counts(group, invitedOnly, statuses) {
  const d = invitedOnly ? group.invited : group.records;
  const n = statuses.reduce((sum, s) => sum + group.invitedStatuses[s], 0);
  requireValid(Number.isSafeInteger(n) && n >= 0 && n <= d && d <= group.records);
  return [n, d];
}
function endpoint(n, d, s, f, z, chooseS, chooseF) {
  const nn = n + chooseS, dd = d + chooseS + chooseF;
  requireValid(dd > 0 && nn >= 0 && nn <= dd && chooseS <= s && chooseF <= f);
  return {
    fraction: fraction(nn, dd), eligible_numerator: nn, eligible_denominator: dd,
    unknown_eligible_successes: chooseS, unknown_eligible_failures: chooseF,
    unknown_eligible_nondenominator: 0, unknown_ineligible_successes: s - chooseS,
    unknown_ineligible_failures: f - chooseF, unknown_ineligible_nondenominator: z,
    unknown_eligibility_assigned_count: s + f + z,
  };
}
function metric(eligible, unknown, invitedOnly, statuses) {
  const [n, d] = counts(eligible, invitedOnly, statuses);
  const [s, denom] = counts(unknown, invitedOnly, statuses);
  const f = denom - s, z = unknown.records - denom;
  const available = d + denom > 0;
  const lo = !available ? null : d || f ? endpoint(n, d, s, f, z, 0, f) : endpoint(n, d, s, f, z, s, 0);
  const hi = !available ? null : d || s ? endpoint(n, d, s, f, z, s, 0) : endpoint(n, d, s, f, z, 0, f);
  return {
    denominator_scope: invitedOnly ? "invited_eligible" : "all_eligible",
    recorded_numerator_statuses: [...statuses],
    known_baseline: { eligible_numerator: n, eligible_denominator: d, fraction: fraction(n, d) },
    unknown_categories: { successes_if_eligible: s, failures_if_eligible: f,
      outside_denominator_even_if_eligible: z, total: unknown.records },
    undefined_assignment_possible: d === 0, valid_assignment_available: available,
    minimum: lo, maximum: hi, bound_scope: "conditional_on_positive_denominator",
  };
}

export function bounds(records) {
  const groups = tally(records);
  const metrics = Object.fromEntries(METRICS.map(([name, inv, statuses]) => [
    name, metric(groups.eligible, groups.unknown, inv, statuses),
  ]));
  return {
    scope: "supplied_synthetic_survey_records_only",
    known_eligibility_fixed: true,
    unknown_assignments_independent_by_assumption: true,
    invitation_and_recorded_response_fixed: true,
    sharp_under_declared_assignment_assumptions: true,
    probability_estimated: false, population_rate_estimated: false,
    causal_effect_verified: false, source_completeness_verified: false,
    total_records: records.length,
    eligibility_counts: Object.fromEntries(ELIGIBILITY.map(e => [e, groups[e].records])),
    metrics,
  };
}
