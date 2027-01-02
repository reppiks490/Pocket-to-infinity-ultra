/* Fixed Node CLI for the pure eligibility bounds module. */
import { readSync } from "node:fs";
import { MAX_BYTES, decodeRequest, bounds } from "./eligibility_bounds.mjs";

try {
  const bytes = Buffer.alloc(MAX_BYTES + 1);
  let used = 0;
  while (used < bytes.length) {
    const n = readSync(0, bytes, used, bytes.length - used, null);
    if (!n) break;
    used += n;
  }
  if (used > MAX_BYTES) throw new RangeError("Input limit.");
  // ignoreBOM=true means the BOM remains visible to strict JSON parsing.
  const text = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(bytes.subarray(0, used));
  const result = bounds(decodeRequest(text).records);
  process.stdout.write(JSON.stringify(result) + "\n");
} catch {
  process.stderr.write('{"error":{"code":"INVALID_INPUT","message":"Expected a bounded synthetic survey records request."}}\n');
  process.exitCode = 2;
}
